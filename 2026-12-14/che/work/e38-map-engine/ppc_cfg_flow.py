#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Conservative CFG-based PPC constant and floating-memory provenance candidates."""

import argparse
import csv
import hashlib
import json
from collections import deque
from difflib import SequenceMatcher
from pathlib import Path

from ppc_evidence import FLOAT_MEMORY, INDEXED, MEMORY, branch_target, signed16


UNKNOWN = None
MAX_ORIGINS = 16
FLOAT_INDEXED = {
    535: ("read", 4), 599: ("read", 8),
    663: ("write", 4), 727: ("write", 8),
}


def merge_value(a, b):
    return a if a == b else UNKNOWN


def merge_state(old, new):
    if old is None:
        return new
    if len(old) == 67 and len(new) == 67:
        return (tuple(merge_value(a, b) for a, b in zip(old[:64], new[:64]))
                + (old[64] & new[64],)
                + tuple(merge_value(a, b) for a, b in zip(old[65:], new[65:])))
    return tuple(merge_value(a, b) for a, b in zip(old, new))


def add_base_hint(left, right):
    """Keep an additive base hint, never a concrete address, for unknown operands."""
    if isinstance(left, int) and isinstance(right, int):
        return (left + right) & 0xFFFFFFFF
    if isinstance(left, tuple) and left[0] == "stack":
        if not isinstance(right, int):
            return None
        offset = (left[1] + right) & 0xFFFFFFFF
        offset = offset - 0x100000000 if offset & 0x80000000 else offset
        return ("stack", offset) if -0x40000000 <= offset <= 0x3FFFFFFF else None
    if isinstance(right, tuple) and right[0] == "stack":
        return add_base_hint(right, left)
    if isinstance(left, int) and (right is None or isinstance(right, tuple)):
        return ("base_plus_unknown", (left + (right[1] if right else 0)) & 0xFFFFFFFF)
    if isinstance(right, int) and (left is None or isinstance(left, tuple)):
        return ("base_plus_unknown", (right + (left[1] if left else 0)) & 0xFFFFFFFF)
    return None


def rotate_mask(word, source, previous, shift):
    """Evaluate PPC word rotate/mask; unknown operands remain unknown."""
    op = word >> 26
    if not isinstance(source, int) or not isinstance(shift, int):
        return None
    if op == 20 and not isinstance(previous, int):
        return None
    begin, end = (word >> 6) & 31, (word >> 1) & 31
    mask = 0
    bit = begin
    while True:
        mask |= 1 << (31 - bit)
        if bit == end:
            break
        bit = (bit + 1) & 31
    shift &= 31
    rotated = ((source << shift) | (source >> ((32 - shift) & 31))) & 0xFFFFFFFF
    return ((previous & ~mask) | (rotated & mask)) & 0xFFFFFFFF if op == 20 else rotated & mask


def sign_extend(value, width):
    if not isinstance(value, int):
        return None
    value &= (1 << width) - 1
    return (value - (1 << width) if value & (1 << (width - 1)) else value) & 0xFFFFFFFF


def target_conditional(word, pc):
    delta = word & 0xFFFC
    if delta & 0x8000:
        delta -= 0x10000
    return (delta if word & 2 else pc + delta) & 0xFFFFFFFF


def image_jump_table_candidates(data, functions, edges):
    """Recognize a bounded seven-way PPC table, conditional on the image map."""
    exported = {}
    for row in edges:
        if row.get("flow_type") == "COMPUTED_JUMP" and row.get("target_in_function") == "true":
            key = (int(row["function_entry"], 16), int(row["reference_instruction"], 16))
            exported.setdefault(key, set()).add(int(row["reference_target"], 16))
    result = {}
    for entry, words in functions.items():
        for pc, word in words.items():
            if word != 0x4E800420 or pc < 24:
                continue
            preceding = [words.get(pc - offset) for offset in (24, 20, 16, 12, 8, 4)]
            if None in preceding:
                continue
            compare, shift, high, guard, load, move = preceding
            if (compare != 0x280B0006 or shift != 0x556B103A
                    or high & 0xFFFF0000 != 0x3D8B0000
                    or guard & 0xFFFF0003 != 0x41810000
                    or load & 0xFFFF0000 != 0x816C0000 or move != 0x7D6903A6):
                continue
            table = (signed16(high & 0xFFFF) * 65536 + signed16(load & 0xFFFF)) & 0xFFFFFFFF
            if table != pc + 4 or table + 28 > len(data):
                continue
            targets = [int.from_bytes(data[table + i * 4:table + i * 4 + 4], "big") for i in range(7)]
            if (any(target not in words for target in targets)
                    or exported.get((entry, pc)) != set(targets)):
                continue
            result[(entry, pc)] = {"table": table, "targets": targets}
    return result


def load_export(directory, image):
    """Verify every exported instruction against the supplied immutable image."""
    data = image.read_bytes()
    functions = {}
    with (directory / "functions.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if row.get("entry"):
                entry = int(row["entry"], 16)
                if entry in functions:
                    raise ValueError(f"duplicate entry {entry:#x}")
                functions[entry] = {}
    with (directory / "instructions.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            entry = int(row["function_entry"], 16)
            pc = int(row["address"], 16)
            raw = bytes.fromhex(row["bytes"])
            if entry not in functions or pc < 0 or len(raw) != 4 or data[pc:pc + 4] != raw:
                raise ValueError(f"instruction/image mismatch at {pc:#x}")
            if pc in functions[entry]:
                raise ValueError(f"duplicate instruction at {pc:#x}")
            functions[entry][pc] = int.from_bytes(raw, "big")
    if any(entry not in words for entry, words in functions.items()):
        raise ValueError("function entry lacks an instruction")
    return data, functions


def register_clobbers(functions, entry, memo=None, visiting=None):
    """Prove a limited direct callee's register writes; unknown cases fail closed."""
    memo = {} if memo is None else memo
    visiting = set() if visiting is None else visiting
    if entry in memo:
        return memo[entry]
    if entry in visiting or entry not in functions:
        return None
    visiting = visiting | {entry}
    pending, seen, g_writes, f_writes = [entry], set(), set(), set()
    returned = False
    words = functions[entry]
    while pending:
        pc = pending.pop()
        if pc in seen:
            continue
        if pc not in words:
            memo[entry] = None
            return None
        seen.add(pc)
        word = words[pc]
        op = word >> 26
        rt, ra = (word >> 21) & 31, (word >> 16) & 31
        xo = (word >> 1) & 1023
        destinations = [pc + 4]
        if op in (7, 14, 15):
            g_writes.add(rt)
        elif op in (20, 21, 23, 24, 25):
            g_writes.add(ra)
        elif op == 31 and xo in (266, 444):
            g_writes.add(rt if xo == 266 else ra)
        elif op == 31 and xo in (922, 954) and (word >> 11) & 31 == 0:
            g_writes.add(ra)
        elif op == 31 and xo in (597, 725):
            count = ((word >> 11) & 31) or 32
            destinations_written = {(rt + i) % 32 for i in range((count + 3) // 4)}
            if xo == 597:
                if ra in destinations_written:
                    memo[entry] = None
                    return None
                g_writes.update(destinations_written)
        elif op in (33, 35, 41, 43):
            if ra == 0 or ra == rt:
                memo[entry] = None
                return None
            g_writes.update((rt, ra))
        elif op in (37, 39, 45):
            if ra == 0:
                memo[entry] = None
                return None
            g_writes.add(ra)
        elif op in MEMORY or op in FLOAT_MEMORY or (op == 31 and xo in (*INDEXED, *FLOAT_INDEXED)):
            indexed = op == 31
            floating = op in FLOAT_MEMORY or (indexed and xo in FLOAT_INDEXED)
            table = (FLOAT_INDEXED if floating else INDEXED) if indexed else (
                FLOAT_MEMORY if floating else MEMORY)
            kind, _ = table[xo if indexed else op]
            if kind == "read":
                (f_writes if floating else g_writes).add(rt)
        elif op in (59, 63) and ((word >> 1) & 31) in (18, 20, 21, 25):
            f_writes.add(rt)
        elif op in (10, 11) or (op == 31 and xo in (0, 32)):
            pass
        elif op == 16 and not word & 1:
            destinations.append(target_conditional(word, pc))
        elif op == 18:
            target = branch_target(word, pc)
            if word & 1:
                child = register_clobbers(functions, target, memo, visiting)
                if child is None:
                    memo[entry] = None
                    return None
                g_writes.update(child[0])
                f_writes.update(child[1])
            else:
                destinations = [target]
        elif word == 0x4E800020:
            returned = True
            destinations = []
        else:
            memo[entry] = None
            return None
        pending.extend(destinations)
    if not returned:
        memo[entry] = None
        return None
    memo[entry] = (frozenset(g_writes), frozenset(f_writes))
    return memo[entry]


def constant_return(functions, entry, incoming, clobber_cache, visiting=None):
    """Return a proven constant r3 for a completely modeled direct callee."""
    visiting = set() if visiting is None else visiting
    if entry in visiting or entry not in functions:
        return None
    visiting = visiting | {entry}
    words = functions[entry]
    states, queue = {entry: tuple(incoming)}, deque([entry])
    returns = {}
    updates = 0
    while queue:
        pc = queue.popleft()
        updates += 1
        if updates > 50000 or pc not in words:
            return None
        g = list(states[pc])
        word = words[pc]
        op = word >> 26
        rt, ra, rb = (word >> 21) & 31, (word >> 16) & 31, (word >> 11) & 31
        xo, imm = (word >> 1) & 1023, word & 0xFFFF
        targets = [pc + 4]
        if op in (14, 15):
            base = 0 if ra == 0 else g[ra]
            delta = signed16(imm) * (65536 if op == 15 else 1)
            g[rt] = None if base is None else add_base_hint(base, delta)
        elif op == 7:
            g[rt] = (g[ra] * signed16(imm)) & 0xFFFFFFFF if isinstance(g[ra], int) else None
        elif op in (20, 21, 23):
            g[ra] = rotate_mask(word, g[rt], g[ra], g[rb] if op == 23 else rb)
        elif op in (24, 25):
            g[ra] = g[rt] | (imm << (16 if op == 25 else 0)) if isinstance(g[rt], int) else None
        elif op == 31 and xo in (266, 444):
            left, right = g[ra if xo == 266 else rt], g[rb]
            dest = rt if xo == 266 else ra
            g[dest] = add_base_hint(left, right) if xo == 266 else (
                left | right if isinstance(left, int) and isinstance(right, int) else None)
        elif op == 31 and xo in (922, 954) and rb == 0:
            g[ra] = sign_extend(g[rt], 16 if xo == 922 else 8)
        elif op in (33, 35, 41, 43):
            if ra == 0 or ra == rt:
                return None
            g[ra] = add_base_hint(g[ra], signed16(imm)) if g[ra] is not None else None
            g[rt] = None
        elif op in (37, 39, 45):
            if ra == 0:
                return None
            g[ra] = add_base_hint(g[ra], signed16(imm)) if g[ra] is not None else None
        elif op in MEMORY or op in FLOAT_MEMORY or (op == 31 and xo in (*INDEXED, *FLOAT_INDEXED)):
            indexed = op == 31
            floating = op in FLOAT_MEMORY or (indexed and xo in FLOAT_INDEXED)
            table = (FLOAT_INDEXED if floating else INDEXED) if indexed else (
                FLOAT_MEMORY if floating else MEMORY)
            if table[xo if indexed else op][0] == "read" and not floating:
                g[rt] = None
        elif op in (59, 63) and ((word >> 1) & 31) in (18, 20, 21, 25):
            pass
        elif op in (10, 11) or (op == 31 and xo in (0, 32)):
            pass
        elif op == 16 and not word & 1:
            targets.append(target_conditional(word, pc))
        elif op == 18:
            dest = branch_target(word, pc)
            if word & 1:
                clobbers = register_clobbers(functions, dest, clobber_cache)
                if clobbers is None:
                    return None
                value = constant_return(functions, dest, g, clobber_cache, visiting)
                for register in clobbers[0]:
                    g[register] = None
                g[3] = value
            else:
                targets = [dest]
        elif word == 0x4E800020:
            returns[pc] = g[3]
            continue
        else:
            return None
        for dest in targets:
            if dest not in words:
                return None
            merged = merge_state(states.get(dest), tuple(g))
            if dest not in states or merged != states[dest]:
                states[dest] = merged
                queue.append(dest)
    if not returns:
        return None
    values = set(returns.values())
    return next(iter(values)) if len(values) == 1 and isinstance(next(iter(values)), int) else None


def run(functions, seeds, max_updates=1000000, image_jump_tables=None,
        allow_unknown_indirect_returns=False, allow_cross_function_direct_jumps=False):
    """Propagate constants over direct CFG edges, with conservative call clobbers.

    FPR values are sets of known memory load addresses, not numerical values.
    Unequal paths join to unknown; unsupported instructions clear all tracked
    state. Direct calls into exported entries are analyzed with incoming state,
    while continuations retain only registers proved unchanged on all modeled
    callee paths. Unknown, recursive or partially decoded callees clobber all.
    """
    initial = [UNKNOWN] * 64
    initial[1] = ("stack", 0)
    empty = tuple(initial) + (frozenset(), None, None)
    states, queue, events = {}, deque(), {}
    unresolved_edges = set()
    calls = set()
    indirect_calls = set()
    indirect_jumps = set()
    clobber_cache = {}
    image_jump_tables = {} if image_jump_tables is None else image_jump_tables
    used_image_jump_tables = set()
    assumed_indirect_returns = set()
    cross_function_jumps = set()
    owners = {}
    if allow_cross_function_direct_jumps:
        for owner, words in functions.items():
            for address in words:
                owners.setdefault(address, []).append(owner)

    def enqueue(entry, pc, state):
        if entry not in functions or pc not in functions[entry]:
            unresolved_edges.add((entry, pc))
            return
        key = (entry, pc)
        merged = merge_state(states.get(key), state)
        if key not in states or merged != states[key]:
            states[key] = merged
            queue.append(key)

    for seed in seeds:
        if seed not in functions:
            raise ValueError(f"seed {seed:#x} is not an exported function entry")
        enqueue(seed, seed, empty)
    updates = 0
    while queue:
        entry, pc = queue.popleft()
        updates += 1
        if updates > max_updates:
            raise ValueError("dataflow iteration limit exceeded; no partial result emitted")
        g = list(states[(entry, pc)][:32])
        f = list(states[(entry, pc)][32:64])
        stack = set(states[(entry, pc)][64])
        lr, ctr = states[(entry, pc)][65:]
        word = functions[entry][pc]
        op = word >> 26
        rt, ra, rb = (word >> 21) & 31, (word >> 16) & 31, (word >> 11) & 31
        imm = word & 0xFFFF
        next_pc = pc + 4
        event = None
        targets = None
        if op in (14, 15):
            base = 0 if ra == 0 else g[ra]
            delta = signed16(imm) * (65536 if op == 15 else 1)
            g[rt] = None if base is None else add_base_hint(base, delta)
        elif op == 7:
            g[rt] = (g[ra] * signed16(imm)) & 0xFFFFFFFF if isinstance(g[ra], int) else None
        elif op in (20, 21, 23):
            g[ra] = rotate_mask(word, g[rt], g[ra], g[rb] if op == 23 else rb)
        elif op in (24, 25):
            g[ra] = g[rt] | (imm << (16 if op == 25 else 0)) if isinstance(g[rt], int) else None
        elif op == 31 and ((word >> 1) & 1023) in (266, 444):
            xo = (word >> 1) & 1023
            left, right = g[ra if xo == 266 else rt], g[rb]
            dest = rt if xo == 266 else ra
            g[dest] = add_base_hint(left, right) if xo == 266 else (
                left | right if isinstance(left, int) and isinstance(right, int) else None)
        elif op == 31 and ((word >> 1) & 1023) in (922, 954) and rb == 0:
            g[ra] = sign_extend(g[rt], 16 if ((word >> 1) & 1023) == 922 else 8)
        elif op == 31 and ((word >> 1) & 1023) in (339, 467):
            spr = ((word >> 16) & 31) | ((word >> 6) & 0x3E0)
            xo = (word >> 1) & 1023
            if spr not in (8, 9) or word & 1:
                g, f, stack, lr, ctr = [None] * 32, [None] * 32, set(), None, None
            elif xo == 339:
                g[rt] = lr if spr == 8 else ctr
            elif spr == 8:
                lr = g[rt]
            else:
                ctr = g[rt]
        elif op == 31 and ((word >> 1) & 1023) in (597, 725):
            xo = (word >> 1) & 1023
            count = rb or 32
            registers = {(rt + i) % 32 for i in range((count + 3) // 4)}
            base = 0 if ra == 0 else g[ra]
            if xo == 597 and ra in registers:
                g, f = [None] * 32, [None] * 32
                unresolved_edges.add((entry, pc))
                targets = []
            else:
                if xo == 725:
                    stack.clear()
                event = {"access": "read" if xo == 597 else "write", "width": count,
                         "address": base if isinstance(base, int) else None, "floating": False,
                         "form": "string_immediate", "base_register": ra,
                         "base_value": base if isinstance(base, int) else None,
                         "base_hint": base[1] if isinstance(base, tuple) and base[0] == "base_plus_unknown" else None,
                         "stack_offset": base[1] if isinstance(base, tuple) and base[0] == "stack" else None,
                         "index_register": None, "index_value": None,
                         "displacement": 0, "float_origins": None,
                         "stored_value": None}
                if xo == 597:
                    for register in registers:
                        g[register] = None
        elif op in (33, 35, 41, 43):
            if ra == 0 or ra == rt:
                unresolved_edges.add((entry, pc))
                continue
            width = {33: 4, 35: 1, 41: 2, 43: 2}[op]
            base = g[ra]
            address = add_base_hint(base, signed16(imm)) if base is not None else None
            stack_offset = address[1] if isinstance(address, tuple) and address[0] == "stack" else None
            values = [value for off, length, value in stack if off == stack_offset and length == width]
            g[rt] = values[0] if width == 4 and stack_offset is not None and len(values) == 1 else None
            g[ra] = address
            event = {"access": "read", "width": width,
                     "address": address if isinstance(address, int) else None,
                     "floating": False, "form": "displacement_update",
                     "base_register": ra, "base_value": base if isinstance(base, int) else None,
                     "base_hint": address[1] if isinstance(address, tuple) and address[0] == "base_plus_unknown" else None,
                     "stack_offset": stack_offset, "index_register": None, "index_value": None,
                     "displacement": signed16(imm), "float_origins": None, "stored_value": None}
        elif op in (37, 39, 45):
            if ra == 0:
                unresolved_edges.add((entry, pc))
                continue
            width = {37: 4, 39: 1, 45: 2}[op]
            stored = g[rt]
            base = g[ra]
            address = add_base_hint(base, signed16(imm)) if base is not None else None
            if isinstance(address, tuple) and address[0] == "stack":
                offset = address[1]
                stack = {slot for slot in stack if not (slot[0] < offset + width and offset < slot[0] + slot[1])}
                if width == 4 and stored is not None:
                    stack.add((offset, 4, stored))
            else:
                stack.clear()
            g[ra] = address
            event = {"access": "write", "width": width,
                     "address": address if isinstance(address, int) else None,
                     "floating": False, "form": "displacement_update",
                     "base_register": ra, "base_value": base if isinstance(base, int) else None,
                     "base_hint": address[1] if isinstance(address, tuple) and address[0] == "base_plus_unknown" else None,
                     "stack_offset": address[1] if isinstance(address, tuple) and address[0] == "stack" else None,
                     "index_register": None, "index_value": None,
                     "displacement": signed16(imm), "float_origins": None,
                     "stored_value": stored & ((1 << (width * 8)) - 1) if isinstance(stored, int) else None}
        elif (op in MEMORY or op in FLOAT_MEMORY
              or (op == 31 and ((word >> 1) & 1023) in (*INDEXED, *FLOAT_INDEXED))):
            indexed = op == 31
            xo = (word >> 1) & 1023
            floating = op in FLOAT_MEMORY or (indexed and xo in FLOAT_INDEXED)
            table = (FLOAT_INDEXED if floating else INDEXED) if indexed else (
                FLOAT_MEMORY if floating else MEMORY)
            kind, width = table[xo if indexed else op]
            base = 0 if ra == 0 else g[ra]
            offset = g[rb] if indexed else signed16(imm)
            combined = add_base_hint(base, offset) if base is not None and offset is not None else None
            address = combined if isinstance(combined, int) else None
            base_hint = combined[1] if isinstance(combined, tuple) and combined[0] == "base_plus_unknown" else None
            stack_offset = combined[1] if isinstance(combined, tuple) and combined[0] == "stack" else None
            origins = None
            if floating:
                if kind == "read":
                    f[rt] = None if address is None else frozenset((address,))
                else:
                    origins = f[rt]
            elif kind == "read":
                values = [value for off, length, value in stack
                          if off == stack_offset and length == width]
                g[rt] = values[0] if width == 4 and stack_offset is not None and len(values) == 1 else None
            if kind == "write":
                if stack_offset is None:
                    stack.clear()
                else:
                    stack = {slot for slot in stack if not (
                        slot[0] < stack_offset + width and stack_offset < slot[0] + slot[1])}
                    if not floating and width == 4 and g[rt] is not None:
                        stack.add((stack_offset, width, g[rt]))
            event = {"access": kind, "width": width, "address": address,
                     "floating": floating, "form": "indexed" if indexed else "displacement",
                     "base_register": ra, "base_value": base if isinstance(base, int) else None,
                     "base_hint": base_hint,
                     "stack_offset": stack_offset,
                     "index_register": rb if indexed else None,
                     "index_value": offset if indexed and isinstance(offset, int) else None,
                     "displacement": None if indexed else offset,
                     "float_origins": sorted(origins) if origins is not None else None,
                     "stored_value": (
                         g[rt] & ((1 << (width * 8)) - 1)
                         if kind == "write" and not floating and isinstance(g[rt], int)
                         else None)}
        elif op in (59, 63) and ((word >> 1) & 31) in (18, 20, 21, 25):
            xo = (word >> 1) & 31
            other = (word >> 6) & 31 if xo == 25 else rb
            left, right = f[ra], f[other]
            merged = None if left is None or right is None else left | right
            f[rt] = merged if merged is not None and len(merged) <= MAX_ORIGINS else None
        elif op in (10, 11) or (op == 31 and ((word >> 1) & 1023) in (0, 32)):
            pass
        elif op == 18:
            dest = branch_target(word, pc)
            if word & 1:
                calls.add((entry, pc, dest))
                if dest in functions:
                    enqueue(dest, dest, tuple(g + f) + (frozenset(), next_pc, ctr))
                else:
                    unresolved_edges.add((entry, dest))
                clobbers = register_clobbers(functions, dest, clobber_cache)
                if clobbers is None:
                    g, f = [None] * 32, [None] * 32
                else:
                    returned = constant_return(functions, dest, g, clobber_cache)
                    for register in clobbers[0]:
                        g[register] = None
                    for register in clobbers[1]:
                        f[register] = None
                    if returned is not None:
                        g[3] = returned
                stack.clear()
                lr = ctr = None
                targets = [next_pc]
            else:
                other = owners.get(dest, [])
                if (allow_cross_function_direct_jumps and dest not in functions[entry]
                        and len(other) == 1):
                    cross_function_jumps.add((entry, pc, other[0], dest))
                    enqueue(other[0], dest, tuple(g + f) + (frozenset(stack), lr, ctr))
                    targets = []
                else:
                    targets = [dest]
        elif op == 16:
            if word & 1:
                # Conditional link semantics are not modeled across either path.
                g, f = [None] * 32, [None] * 32
                stack.clear()
                lr = ctr = None
            targets = [next_pc, target_conditional(word, pc)]
        elif op == 17:
            unresolved_edges.add((entry, pc))
            targets = []
        elif word in (0x4E800021, 0x4E800421):
            dest = lr if ((word >> 1) & 1023) == 16 else ctr
            if isinstance(dest, int) and dest % 4 == 0:
                indirect_calls.add((entry, pc, dest))
                if dest in functions:
                    enqueue(dest, dest, tuple(g + f) + (frozenset(), next_pc, ctr))
                else:
                    unresolved_edges.add((entry, dest))
                clobbers = register_clobbers(functions, dest, clobber_cache)
                if clobbers is None:
                    g, f = [None] * 32, [None] * 32
                else:
                    returned = constant_return(functions, dest, g, clobber_cache)
                    for register in clobbers[0]:
                        g[register] = None
                    for register in clobbers[1]:
                        f[register] = None
                    if returned is not None:
                        g[3] = returned
                stack.clear()
                lr = ctr = None
                targets = [next_pc]
            else:
                unresolved_edges.add((entry, pc))
                if allow_unknown_indirect_returns:
                    assumed_indirect_returns.add((entry, pc))
                    g, f, stack, lr, ctr = [None] * 32, [None] * 32, set(), None, None
                    targets = [next_pc]
                else:
                    targets = []
        elif word in (0x4E800020, 0x4E800420):
            dest = lr if word == 0x4E800020 else ctr
            if isinstance(dest, int) and dest % 4 == 0 and dest in functions[entry]:
                indirect_jumps.add((entry, pc, dest))
                targets = [dest]
            elif word == 0x4E800420 and (entry, pc) in image_jump_tables:
                used_image_jump_tables.add((entry, pc))
                targets = image_jump_tables[(entry, pc)]["targets"]
            else:
                unresolved_edges.add((entry, pc))
                targets = []
        elif op == 19:
            # Computed branches and returns have no guessed fallthrough.
            unresolved_edges.add((entry, pc))
            targets = []
        else:
            g, f = [None] * 32, [None] * 32
            stack.clear()
            lr = ctr = None
        if event is not None:
            events[(entry, pc)] = event
        state = tuple(g + f) + (frozenset(stack), lr, ctr)
        for dest in targets if targets is not None else [next_pc]:
            if dest in functions[entry]:
                enqueue(entry, dest, state)
            elif dest in functions and targets is not None:
                enqueue(dest, dest, state)
            else:
                unresolved_edges.add((entry, dest))
    call_graph = {}
    for entry, pc, dest in calls:
        call_graph.setdefault(entry, []).append((pc, dest))
    summaries = []
    for entry in sorted({item[0] for item in states}):
        reached, pending = {entry}, [entry]
        missing = set()
        while pending:
            current = pending.pop()
            for pc, dest in call_graph.get(current, []):
                if dest not in functions:
                    missing.add((current, pc, dest))
                elif dest not in reached:
                    reached.add(dest)
                    pending.append(dest)
        summaries.append({
            "function": entry,
            "known_transitive_functions": sorted(reached),
            "observed_transitive_memory_operations": sum(
                function in reached for function, _ in events),
            "unexported_direct_calls": [
                {"function": fn, "pc": pc, "target": dest}
                for fn, pc, dest in sorted(missing)
            ],
        })
    return {
        "schema": "e38-ppc-cfg-flow-v1",
        "entries": [f"{entry:#x}" for entry in seeds],
        "reachable_instruction_candidates": len(states),
        "state_updates": updates,
        "memory_accesses": [{"function": entry, "pc": pc, **event}
                            for (entry, pc), event in sorted(events.items())],
        "direct_calls": [{"function": entry, "pc": pc, "target": dest,
                          "target_exported": dest in functions,
                          "modeled_possible_gpr_writes": (
                              sorted(clobber_cache[dest][0])
                              if clobber_cache.get(dest) is not None else None),
                          "modeled_possible_fpr_writes": (
                              sorted(clobber_cache[dest][1])
                              if clobber_cache.get(dest) is not None else None)}
                         for entry, pc, dest in sorted(calls)],
        "known_indirect_calls": [{"function": entry, "pc": pc, "target": dest,
                                  "target_exported": dest in functions}
                                 for entry, pc, dest in sorted(indirect_calls)],
        "known_intra_function_indirect_jumps": [
            {"function": entry, "pc": pc, "target": dest}
            for entry, pc, dest in sorted(indirect_jumps)],
        "image_backed_jump_tables_used": [
            {"function": entry, "branch_pc": pc, **image_jump_tables[(entry, pc)]}
            for entry, pc in sorted(used_image_jump_tables)],
        "assumed_unknown_indirect_returns": [
            {"function": entry, "pc": pc} for entry, pc in sorted(assumed_indirect_returns)],
        "cross_function_direct_jumps": [
            {"function": entry, "pc": pc, "target_owner": owner, "target": dest}
            for entry, pc, owner, dest in sorted(cross_function_jumps)],
        "call_summaries": summaries,
        "unresolved_edges": [{"function": entry, "address": pc}
                             for entry, pc in sorted(unresolved_edges)],
        "limitations": [
            "Candidates only: ROM base zero and exported function boundaries are unverified.",
            "Branches are both explored; unknown indirect targets, return edges and non-exported callees are unresolved.",
            "Unconditional linked LR/CTR calls are candidates only when the tracked target is a known aligned constant.",
            "Unlinked LR/CTR jumps are followed only to a known aligned instruction within the same exported function.",
            "Optional image-backed jump tables assume the unverified base-zero image map and immutable table bytes.",
            "Optional continuation after unknown indirect calls assumes they return; all register and stack facts are cleared.",
            "Optional cross-function direct jumps use unique exported instruction ownership, which is not independently verified.",
            "Call continuations retain only registers proven unchanged by a limited static callee summary.",
            "A constant r3 return is retained only when all modeled callee return paths agree; unsupported paths fail closed.",
            "Unknown, unsupported, recursive, computed or unexported callee paths clobber all registers.",
            "Transitive counts use direct calls only; they are not complete memory-effect summaries or runtime counts.",
            "Unsupported instructions clear all tracked constants and FPR origins.",
            "Floating origins are memory addresses only, not values, units or complete alias evidence.",
            "Stored integer constants are truncated to access width, not runtime values or proof of a predicate.",
            "Stack-relative offsets use a symbolic entry stack pointer, not a physical RAM address; calls and unknown stores clear spills.",
            "Additive base hints contain unknown unbounded terms and are not effective addresses or object bounds.",
            "Unequal incoming states join to unknown; unknown indexes and update forms other than lwzu, lbzu, lhzu, lhau, stwu, stbu and sthu are unresolved.",
            "No runtime reachability, mapping verification or calibration safety is established.",
        ],
    }


def analyze_export(directory, image, seeds, allow_image_jump_tables=False,
                   allow_unknown_indirect_returns=False, allow_cross_function_direct_jumps=False):
    data, functions = load_export(directory, image)
    tables = {}
    if allow_image_jump_tables:
        with (directory / "cfg-edges.csv").open(encoding="utf-8", newline="") as stream:
            tables = image_jump_table_candidates(data, functions, csv.DictReader(stream))
    result = run(functions, seeds, image_jump_tables=tables,
                 allow_unknown_indirect_returns=allow_unknown_indirect_returns,
                 allow_cross_function_direct_jumps=allow_cross_function_direct_jumps)
    result["image_sha256"] = hashlib.sha256(data).hexdigest()
    result["export"] = str(directory.resolve())
    result["export_sha256"] = {
        name: hashlib.sha256((directory / name).read_bytes()).hexdigest()
        for name in ("functions.csv", "instructions.csv")
    }
    if allow_image_jump_tables:
        result["export_sha256"]["cfg-edges.csv"] = hashlib.sha256(
            (directory / "cfg-edges.csv").read_bytes()).hexdigest()
    result["allow_image_jump_tables"] = allow_image_jump_tables
    result["allow_unknown_indirect_returns"] = allow_unknown_indirect_returns
    result["allow_cross_function_direct_jumps"] = allow_cross_function_direct_jumps
    result["analyzer_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return result


def compare_flows(source, target):
    """Compare observed operation shapes only; no address equivalence is inferred."""
    for data in (source, target):
        if data.get("schema") != "e38-ppc-cfg-flow-v1" or not data.get("analyzer_sha256"):
            raise ValueError("unrecognized or unbound flow evidence")
    if source["analyzer_sha256"] != target["analyzer_sha256"]:
        raise ValueError("flow evidence was generated by different analyzer revisions")

    def profiles(data):
        result = {}
        for item in data["memory_accesses"]:
            profile = result.setdefault(item["function"], [])
            profile.append((item["access"], item["width"], item["floating"], item["form"]))
        return result

    src, dst = profiles(source), profiles(target)
    def unresolved_by_function(data):
        if "unresolved_edges" not in data:
            return None
        counts = {}
        for edge in data["unresolved_edges"]:
            counts[edge["function"]] = counts.get(edge["function"], 0) + 1
        return counts
    src_unresolved, dst_unresolved = unresolved_by_function(source), unresolved_by_function(target)
    pairs = []
    for s, a in sorted(src.items()):
        for t, b in sorted(dst.items()):
            source_edges = src_unresolved.get(s, 0) if src_unresolved is not None else None
            target_edges = dst_unresolved.get(t, 0) if dst_unresolved is not None else None
            pairs.append({"source_function": s, "target_function": t,
                          "memory_operation_sequence_similarity": round(
                              SequenceMatcher(None, a, b, autojunk=False).ratio(), 6),
                          "source_memory_operation_count": len(a),
                          "target_memory_operation_count": len(b),
                          "source_unresolved_edge_count": source_edges,
                          "target_unresolved_edge_count": target_edges,
                          "warnings": (
                              (["short_operation_sequence"] if min(len(a), len(b)) < 3 else [])
                              + (["unknown_edge_coverage"] if source_edges is None
                                 or target_edges is None else [])
                              + (["unresolved_control_flow"] if source_edges or target_edges else [])),
                          "status": "candidate"})
    pairs.sort(key=lambda item: (-item["memory_operation_sequence_similarity"],
                                 -min(item["source_memory_operation_count"],
                                      item["target_memory_operation_count"]),
                                 item["source_function"], item["target_function"]))
    return {
        "schema": "e38-ppc-cfg-flow-match-v1",
        "source_image_sha256": source["image_sha256"],
        "target_image_sha256": target["image_sha256"],
        "analyzer_sha256": source["analyzer_sha256"],
        "ranking": "sequence similarity descending, then shorter sequence length descending, then addresses",
        "matches": pairs,
        "limitations": [
            "Cartesian memory-operation comparisons, not independently verified function matches.",
            "Operation shapes omit exact addresses, actual values, reachability and physical semantics.",
            "Incomplete CFG, unresolved aliases and unsupported instructions can alter profiles.",
            "Ranking is a descriptive heuristic, not confidence, identity or independent validation.",
            "Not a calibration table, axis, reviewed export or safety determination.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("image", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", action="append", required=True, type=lambda s: int(s, 0))
    args = parser.parse_args()
    result = analyze_export(args.export, args.image, args.seed)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(f"{len(result['memory_accesses'])} memory candidates; {len(result['unresolved_edges'])} unresolved edges")


if __name__ == "__main__":
    main()
