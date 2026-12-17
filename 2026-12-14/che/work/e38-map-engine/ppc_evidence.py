#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Bounded PowerPC evidence locators, not a control-flow or execution model."""

import hashlib
import struct
from pathlib import Path


def signed16(value):
    return value - 0x10000 if value & 0x8000 else value


def branch_target(word, pc):
    displacement = word & 0x03FFFFFC
    if displacement & 0x02000000:
        displacement -= 0x04000000
    return (displacement if word & 2 else pc + displacement) & 0xFFFFFFFF


# Non-update D-form load/store width and access.
MEMORY = {
    32: ("read", 4), 34: ("read", 1), 36: ("write", 4),
    38: ("write", 1), 40: ("read", 2), 42: ("read", 2),
    44: ("write", 2),
}
UPDATE_MEMORY = {
    33: ("read", 4), 35: ("read", 1), 41: ("read", 2),
    43: ("read", 2), 37: ("write", 4), 39: ("write", 1),
    45: ("write", 2),
}
FLOAT_MEMORY = {
    48: ("read", 4), 50: ("read", 8),
    52: ("write", 4), 54: ("write", 8),
}
# X-form indexed forms, XO values; update forms intentionally excluded.
INDEXED = {
    23: ("read", 4), 87: ("read", 1), 279: ("read", 2),
    343: ("read", 2), 151: ("write", 4), 215: ("write", 1),
    407: ("write", 2),
}


def scan(image, start, end, addresses=()):
    """Scan aligned words, tracking constants only in straight-line code.

    Unknown instructions and branches invalidate all tracked registers. Resolved
    addresses are candidates: the supplied interval may include data or unreachable
    code, and indirect pointers/cross-block dataflow are deliberately not inferred.
    """
    if start < 0 or end > len(image) or start >= end or start % 4 or end % 4:
        raise ValueError("scan range must be nonempty, 4-byte aligned and inside image")
    regs = [None] * 32
    result = []
    constants = []
    wanted = set(addresses)
    unresolved_indexed = 0
    for pc in range(start, end, 4):
        word = struct.unpack_from(">I", image, pc)[0]
        op = word >> 26
        rt, ra, rb = (word >> 21) & 31, (word >> 16) & 31, (word >> 11) & 31
        imm = word & 0xFFFF
        if op in (14, 15):
            base = 0 if ra == 0 else regs[ra]
            value = signed16(imm) * (65536 if op == 15 else 1)
            regs[rt] = None if base is None else (base + value) & 0xFFFFFFFF
            if regs[rt] in wanted:
                constants.append({"pc": pc, "word": f"{word:08x}",
                                  "register": rt, "value": regs[rt]})
        elif op in (24, 25):
            value = imm << (16 if op == 25 else 0)
            regs[ra] = None if regs[rt] is None else regs[rt] | value
            if regs[ra] in wanted:
                constants.append({"pc": pc, "word": f"{word:08x}",
                                  "register": ra, "value": regs[ra]})
        elif op == 31 and ((word >> 1) & 1023) in (266, 444):
            xo = (word >> 1) & 1023
            left, right = regs[ra if xo == 266 else rt], regs[rb]
            dest = rt if xo == 266 else ra
            if left is None or right is None:
                regs[dest] = None
            elif xo == 266:
                regs[dest] = (left + right) & 0xFFFFFFFF
            else:
                regs[dest] = left | right
            if regs[dest] in wanted:
                constants.append({"pc": pc, "word": f"{word:08x}",
                                  "register": dest, "value": regs[dest]})
        elif op in MEMORY or op in UPDATE_MEMORY or op in FLOAT_MEMORY or (op == 31 and ((word >> 1) & 1023) in INDEXED):
            indexed = op == 31
            floating = op in FLOAT_MEMORY
            update = op in UPDATE_MEMORY
            kind, width = (INDEXED[(word >> 1) & 1023] if indexed else
                           FLOAT_MEMORY[op] if floating else
                           UPDATE_MEMORY[op] if update else MEMORY[op])
            if update and (ra == 0 or (kind == "read" and rt == ra)):
                regs = [None] * 32
                continue
            base = 0 if ra == 0 else regs[ra]
            extra = regs[rb] if indexed else signed16(imm)
            address = None if base is None or extra is None else (base + extra) & 0xFFFFFFFF
            if indexed and address is None:
                unresolved_indexed += 1
            result.append({"pc": pc, "word": f"{word:08x}", "access": kind,
                           "width": width, "address": address, "base_register": ra,
                           "base_value": base,
                           "index_register": rb if indexed else None,
                           "form": "indexed" if indexed else
                                   "displacement_update" if update else "displacement"})
            if kind == "read" and not floating:
                regs[rt] = None
            if update:
                regs[ra] = address
        elif op in (10, 11):  # immediate compare: no GPR destination
            pass
        elif op == 31 and ((word >> 1) & 1023) in (0, 32):  # compare
            pass
        elif op in (59, 63):  # floating-point operations do not write GPRs
            pass
        else:
            regs = [None] * 32
    return result, unresolved_indexed, constants


def xrefs(image, start, end, addresses):
    wanted = set(addresses)
    accesses, unresolved, constants = scan(image, start, end, wanted)
    overlaps = []
    for access in accesses:
        address = access["address"]
        if address is None:
            continue
        covered = sorted({(address + offset) & 0xFFFFFFFF
                          for offset in range(1, access["width"])
                          if (address + offset) & 0xFFFFFFFF in wanted})
        if covered:
            overlaps.append({**access, "matched_addresses": covered})
    return {
        "sha256": hashlib.sha256(image).hexdigest(),
        "analyzer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "range": [start, end],
        "addresses": sorted(wanted),
        "accesses": [a for a in accesses if a["address"] in wanted],
        "overlapping_access_candidates": overlaps,
        "unresolved_indexed_base_candidates": [
            a for a in accesses if a["form"] == "indexed" and a["address"] is None
            and a["base_value"] in wanted
        ],
        "constructed_address_candidates": constants,
        "unresolved_indexed_accesses_in_range": unresolved,
        "limitations": [
            "Linear aligned scan may decode data or unreachable code as instructions.",
            "No control-flow merge, cross-branch register tracking or indirect pointer dereference.",
            "Unsupported instructions clear tracked registers; missing results do not prove absence.",
            "Selected integer displacement update forms are tracked; indexed update forms are not.",
            "Floating-point displacement loads/stores are tracked; indexed and update forms are not.",
            "Indexed accesses with unknown index cannot be assigned a specific address.",
            "Overlaps match requested individual bytes, not inferred object widths or aliases through pointers.",
            "An unresolved indexed base match is an array-base candidate, not an access to the base address.",
            "RAM semantics, scheduling, and runtime access are not established.",
        ],
    }


def sites(image, start, end, table_address):
    """Find lis/addi pointer construction followed by a nearby direct call."""
    if start < 0 or end > len(image) or start >= end or start % 4 or end % 4:
        raise ValueError("site range must be nonempty, aligned and inside image")
    found = []
    for pc in range(start, end - 4, 4):
        first = struct.unpack_from(">I", image, pc)[0]
        if first >> 26 != 15 or ((first >> 16) & 31) != 0:
            continue
        reg = (first >> 21) & 31
        # Restrict to adjacent pair: intervening instruction semantics need dataflow.
        second = struct.unpack_from(">I", image, pc + 4)[0]
        if second >> 26 != 14 or ((second >> 21) & 31) != reg or ((second >> 16) & 31) != reg:
            continue
        pointer = (signed16(first & 0xFFFF) * 65536 + signed16(second & 0xFFFF)) & 0xFFFFFFFF
        if pointer != table_address:
            continue
        for call in range(pc + 8, min(pc + 36, end), 4):
            word = struct.unpack_from(">I", image, call)[0]
            op = word >> 26
            if op in (16, 18, 19):
                if op == 18 and word & 1:
                    target = branch_target(word, call)
                    helper = image[target:target + 32] if target + 32 <= len(image) else b""
                    # Preserve opcode/register structure but mask immediates and branch displacements.
                    context = []
                    for at in range(pc, call + 4, 4):
                        raw = struct.unpack_from(">I", image, at)[0]
                        context.append(f"{(raw & (0xFC000003 if raw >> 26 == 18 else 0xFFFF0000)):08x}")
                    predecessor = None
                    if pc >= start + 4:
                        raw = struct.unpack_from(">I", image, pc - 4)[0]
                        if raw >> 26 == 16:
                            predecessor = f"{raw & 0xFFFF0003:08x}"
                        elif raw >> 26 == 18:
                            predecessor = f"{raw & 0xFC000003:08x}"
                    found.append({"pointer_pc": pc, "call_pc": call, "helper": target,
                                  "helper_32_sha256": hashlib.sha256(helper).hexdigest() if helper else None,
                                  "masked_context": context, "preceding_branch": predecessor})
                break
    return found


def match_sites(source, target, start, end, source_table, target_tables):
    if end > len(source) or end > len(target):
        raise ValueError("site scan range exceeds an input image")
    src = sites(source, start, end, source_table)
    matches = []
    for table in target_tables:
        for dst in sites(target, start, end, table):
            for item in src:
                matches.append({
                    "target_table": table, "source_site": item, "target_site": dst,
                    "same_helper_32": bool(item["helper_32_sha256"] and
                                           item["helper_32_sha256"] == dst["helper_32_sha256"]),
                    "same_masked_context": item["masked_context"] == dst["masked_context"],
                    "same_preceding_branch": (item["preceding_branch"] == dst["preceding_branch"]
                                               if item["preceding_branch"] and dst["preceding_branch"]
                                               else None),
                    "status": "candidate",
                })
    return {"source_sha256": hashlib.sha256(source).hexdigest(),
            "target_sha256": hashlib.sha256(target).hexdigest(),
            "scan_range": [start, end], "source_table": source_table,
            "target_tables_supplied": target_tables, "source_sites": src, "matches": matches,
            "limitations": ["Only adjacent lis/addi plus nearby direct calls are examined.",
                            "Only explicitly supplied target addresses are compared.",
                            "Helper prefix and masked context are heuristic, not semantic or runtime proof.",
                            "No target axes, segment identity, or XDF export are established."]}
