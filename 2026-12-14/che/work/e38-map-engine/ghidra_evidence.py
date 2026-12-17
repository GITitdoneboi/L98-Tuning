# SPDX-License-Identifier: GPL-3.0-only
"""Compare bounded Ghidra exports after checking instructions against images."""

import csv
import hashlib
from difflib import SequenceMatcher
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def branch_normalized_prefix(prefix):
    """Mask only direct branch displacements in eight aligned words."""
    normalized = bytearray()
    for offset in range(0, len(prefix), 4):
        word = int.from_bytes(prefix[offset:offset + 4], "big")
        opcode = word >> 26
        if opcode == 18:
            word &= 0xFC000003
        elif opcode == 16:
            word &= 0xFFFF0003
        normalized.extend(word.to_bytes(4, "big"))
    return bytes(normalized)


def branch_evidence(instructions, image):
    """Derive bounded direct calls and local conditional branch shapes from words."""
    addresses = {address for address, _ in instructions}
    calls = []
    branches = []
    for pc, data in instructions:
        word = int.from_bytes(data, "big")
        opcode = word >> 26
        if opcode not in (16, 18):
            continue
        displacement = signed(word & (0x03FFFFFC if opcode == 18 else 0xFFFC),
                              26 if opcode == 18 else 16)
        destination = (displacement if word & 2 else pc + displacement) & 0xFFFFFFFF
        if opcode == 18 and word & 1:
            prefix = image[destination:destination + 32] if 0 <= destination <= len(image) - 32 else b""
            calls.append({"pc": pc, "target": destination,
                          "target_prefix_sha256": hashlib.sha256(prefix).hexdigest() if prefix else None,
                          "branch_normalized_prefix_sha256": (
                              hashlib.sha256(branch_normalized_prefix(prefix)).hexdigest()
                              if prefix else None)})
        elif opcode == 16 and not word & 1:
            # BO/BI and local forward/backward shape; not a reconstructed CFG.
            branches.append({"pc": pc, "target": destination,
                             "condition_bits": (word >> 16) & 0x3FF,
                             "scope": ("local" if destination in addresses else "outside_export"),
                             "direction": ("backward" if destination < pc else "forward")})
    return calls, branches


def load_cfg_edges(path, functions, instruction_words):
    """Check selected exported flow edges; computed targets remain unverified."""
    for function in functions.values():
        function["cfg_direct_edges"] = []
        function["cfg_unverified_edges"] = 0
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            entry = int(row["function_entry"], 16)
            pc = int(row["reference_instruction"], 16)
            if entry not in functions or (entry, pc) not in instruction_words:
                raise ValueError(f"CFG edge lacks exported instruction at {pc:#x}")
            word = instruction_words[(entry, pc)]
            opcode, kind = word >> 26, row["flow_type"]
            if kind.startswith("COMPUTED_"):
                functions[entry]["cfg_unverified_edges"] += 1
                continue
            if kind == "FALL_THROUGH":
                expected = (pc + 4) & 0xFFFFFFFF
            elif ((kind == "CONDITIONAL_JUMP" and opcode == 16 and not word & 1)
                  or (kind == "UNCONDITIONAL_JUMP" and opcode == 18 and not word & 1)
                  or (kind == "UNCONDITIONAL_CALL" and opcode == 18 and word & 1)):
                bits = 16 if opcode == 16 else 26
                displacement = signed(word & (0xFFFC if opcode == 16 else 0x03FFFFFC), bits)
                expected = (displacement if word & 2 else pc + displacement) & 0xFFFFFFFF
            else:
                raise ValueError(f"unsupported CFG edge {kind} at {pc:#x}")
            target = int(row["reference_target"], 16)
            if target != expected:
                raise ValueError(f"CFG edge target mismatch at {pc:#x}")
            if kind in ("CONDITIONAL_JUMP", "UNCONDITIONAL_JUMP"):
                functions[entry]["cfg_direct_edges"].append({
                    "pc": pc, "target": target, "kind": kind,
                    "condition_bits": (word >> 16) & 0x3FF if opcode == 16 else None,
                    "local": (entry, target) in instruction_words,
                    "direction": "backward" if target < pc else "forward",
                })
    for function in functions.values():
        function["cfg_direct_edges"].sort(key=lambda edge: (edge["pc"], edge["target"]))


def load_bundle(directory, image_path):
    directory = Path(directory)
    image_path = Path(image_path)
    image = image_path.read_bytes()
    files = {name: directory / name for name in ("functions.csv", "instructions.csv", "references.csv")}
    functions = {}
    skipped = []
    with files["functions.csv"].open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if not row.get("entry"):
                skipped.append(row.get("seed"))
                continue
            entry = int(row["entry"], 16)
            if entry in functions:
                raise ValueError(f"duplicate function entry {entry:#x}")
            functions[entry] = {"entry": entry, "name": row["name"],
                                "address_count": int(row["address_count"]),
                                "mnemonics": [], "calls": [], "data_references": [],
                                "instructions": []}
    seen = set()
    with files["instructions.csv"].open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            entry = int(row["function_entry"], 16)
            address = int(row["address"], 16)
            data = bytes.fromhex(row["bytes"])
            if entry not in functions or address < 0 or len(data) != 4 or address + len(data) > len(image):
                raise ValueError(f"invalid instruction at {address:#x}")
            if image[address:address + len(data)] != data:
                raise ValueError(f"instruction/image mismatch at {address:#x}")
            if (entry, address) in seen:
                raise ValueError(f"duplicate instruction at {address:#x}")
            seen.add((entry, address))
            functions[entry]["mnemonics"].append(row["mnemonic"])
            functions[entry]["instructions"].append((address, data))
            if len(functions[entry]["mnemonics"]) > 10000:
                raise ValueError("function exceeds supported 10000-instruction limit")
    with files["references.csv"].open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            entry = int(row["function_entry"], 16)
            address = int(row["instruction"], 16)
            if (entry, address) not in seen:
                raise ValueError(f"reference lacks an exported instruction at {address:#x}")
            kind = row["reference_type"]
            ref = {"pc": address, "target": row["target"], "type": kind}
            if "CALL" in kind:
                functions[entry]["calls"].append(ref)
            elif kind in ("READ", "WRITE", "READ_WRITE", "DATA"):
                functions[entry]["data_references"].append(ref)
    for entry, function in functions.items():
        if not function["mnemonics"]:
            raise ValueError(f"no instructions for function {entry:#x}")
    cfg_path = directory / "cfg-edges.csv"
    if cfg_path.exists():
        words = {(entry, pc): int.from_bytes(data, "big")
                 for entry, function in functions.items()
                 for pc, data in function["instructions"]}
        load_cfg_edges(cfg_path, functions, words)
        files["cfg-edges.csv"] = cfg_path
    for entry, function in functions.items():
        function["direct_calls_from_words"], function["conditional_branches_from_words"] = (
            branch_evidence(sorted(function.pop("instructions")), image))
    return {
        "image_path": str(image_path.resolve()), "image_sha256": digest(image_path),
        "bundle_path": str(directory.resolve()),
        "evidence_sha256": {name: digest(path) for name, path in files.items()},
        "functions": functions, "skipped_seeds": skipped,
    }


def compare(source_dir, target_dir, source_image, target_image):
    source = load_bundle(source_dir, source_image)
    target = load_bundle(target_dir, target_image)
    matches = []
    for s in source["functions"].values():
        for t in target["functions"].values():
            similarity = SequenceMatcher(None, s["mnemonics"], t["mnemonics"],
                                         autojunk=False).ratio()
            source_calls = [c["target_prefix_sha256"] for c in s["direct_calls_from_words"]
                            if c["target_prefix_sha256"] is not None]
            target_calls = [c["target_prefix_sha256"] for c in t["direct_calls_from_words"]
                            if c["target_prefix_sha256"] is not None]
            source_normalized_calls = [c["branch_normalized_prefix_sha256"] for c in s["direct_calls_from_words"]
                                       if c["branch_normalized_prefix_sha256"] is not None]
            target_normalized_calls = [c["branch_normalized_prefix_sha256"] for c in t["direct_calls_from_words"]
                                       if c["branch_normalized_prefix_sha256"] is not None]
            branch_key = lambda b: (b["condition_bits"], b["scope"], b["direction"])
            source_branches = [branch_key(b) for b in s["conditional_branches_from_words"]]
            target_branches = [branch_key(b) for b in t["conditional_branches_from_words"]]
            cfg_key = lambda e: (e["kind"], e["condition_bits"], e["local"], e["direction"])
            source_cfg = [cfg_key(edge) for edge in s.get("cfg_direct_edges", [])]
            target_cfg = [cfg_key(edge) for edge in t.get("cfg_direct_edges", [])]
            matches.append({
                "source_entry": s["entry"], "target_entry": t["entry"],
                "mnemonic_sequence_similarity": round(similarity, 6),
                "source_instruction_count": len(s["mnemonics"]),
                "target_instruction_count": len(t["mnemonics"]),
                "source_direct_call_count": len(s["calls"]),
                "target_direct_call_count": len(t["calls"]),
                "source_data_reference_count": len(s["data_references"]),
                "target_data_reference_count": len(t["data_references"]),
                "callee_prefix_sequence_similarity": (
                    round(SequenceMatcher(None, source_calls, target_calls, autojunk=False).ratio(), 6)
                    if source_calls and target_calls else None),
                "source_calls_with_prefix": len(source_calls),
                "target_calls_with_prefix": len(target_calls),
                "callee_branch_normalized_prefix_sequence_similarity": (
                    round(SequenceMatcher(None, source_normalized_calls, target_normalized_calls,
                                          autojunk=False).ratio(), 6)
                    if source_normalized_calls and target_normalized_calls else None),
                "conditional_branch_shape_similarity": (
                    round(SequenceMatcher(None, source_branches, target_branches, autojunk=False).ratio(), 6)
                    if source_branches and target_branches else None),
                "source_conditional_branch_count": len(source_branches),
                "target_conditional_branch_count": len(target_branches),
                "cfg_direct_edge_profile_similarity": (
                    round(SequenceMatcher(None, source_cfg, target_cfg, autojunk=False).ratio(), 6)
                    if source_cfg and target_cfg else None),
                "source_cfg_direct_edge_count": len(source_cfg) if "cfg_direct_edges" in s else None,
                "target_cfg_direct_edge_count": len(target_cfg) if "cfg_direct_edges" in t else None,
                "status": "candidate",
            })
    matches.sort(key=lambda x: (x["source_entry"], -x["mnemonic_sequence_similarity"],
                                x["target_entry"]))
    for bundle in (source, target):
        bundle["function_count"] = len(bundle["functions"])
        bundle["functions"] = [
            {k: v for k, v in f.items() if k != "mnemonics"}
            for f in bundle["functions"].values()
        ]
    return {
        "source": source, "target": target, "matches": matches,
        "limitations": [
            "Ghidra evidence is user-supplied; provenance and processor model are not authenticated.",
            "Only exported seed functions and their Ghidra-defined bodies are compared.",
            "Mnemonic similarity is a locator, not proof of function, table or operating-state equivalence.",
            "Direct call target hashes use only 32 target bytes; identical prefixes can be ambiguous or point to data.",
            "Branch-normalized target prefixes ignore branch destinations and can collide even when behavior differs; other relocation-sensitive immediates remain.",
            "Conditional branch shape is a linear opcode profile, not a control-flow graph or equivalence proof.",
            "CFG direct-edge profile uses exported blocks as context but is a linear locator, not full graph equivalence; computed edges remain unverified.",
            "Ghidra-discovered references and function boundaries may be incomplete or incorrect.",
            "No target axes, calibration segment, physical units, runtime behavior or verified XDF are established.",
        ],
    }
