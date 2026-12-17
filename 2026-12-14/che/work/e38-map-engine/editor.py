#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Offline research browser and strictly synthetic calibration editor."""

from __future__ import annotations

import argparse
import cmd
import hashlib
import json
import shlex
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import e38map
from e38_segments import LAYOUT, TABLE_OFFSET, parse_e38_master_segments, repair_e38_master_integrity


OS_ID = "12624402"
ORIGINAL_SHA256 = "d7bb0384a75ec1a38800e5968833d35edc42e7bdfdcb4e9aa17d6cc9f25e833c"
ROOT = Path(__file__).resolve().parents[4]
RESEARCH_XDF = Path(__file__).resolve().parents[2] / "outputs" / "E38_12624402_Idle_Research_v2.xdf"


@dataclass(frozen=True)
class Definition:
    key: str
    title: str
    offset: int
    rows: int
    columns: int
    bits: int
    signed: bool
    scale: Fraction
    units: str
    x: tuple[str, ...] = ()
    x_units: str = ""
    y: tuple[str, ...] = ()
    y_units: str = ""

    @property
    def size(self) -> int:
        return self.rows * self.columns * (self.bits // 8)


# These are imaginary test data, not definitions for any vehicle firmware.
DEFINITIONS = (
    Definition("scalar", "Synthetic scalar", 0x10540, 1, 1, 8, False, Fraction(1), "count"),
    Definition("curve", "Synthetic curve", 0x10550, 1, 3, 16, True, Fraction(1, 2), "unit",
               ("0", "100", "200"), "synthetic input"),
    Definition("map", "Synthetic map", 0x10560, 2, 3, 16, False, Fraction(1, 4), "unit",
               ("0", "1", "2"), "synthetic X", ("10", "20"), "synthetic Y"),
)
BY_KEY = {definition.key: definition for definition in DEFINITIONS}


def synthetic_image() -> bytes:
    """Create a deterministic non-firmware fixture with valid segment integrity."""
    data = bytearray(0x200000)
    for index, (start_field, end_field, _) in enumerate(LAYOUT):
        start = 0x10000 + index * 0x100
        end = start + 0xFF
        data[TABLE_OFFSET + start_field:TABLE_OFFSET + start_field + 4] = start.to_bytes(4, "big")
        data[TABLE_OFFSET + end_field:TABLE_OFFSET + end_field + 4] = end.to_bytes(4, "big")
        data[start + 0x0E:start + 0x16] = (OS_ID if index == 0 else "00000000").encode("ascii")
    data[0x10540] = 5
    data[0x10550:0x10556] = bytes.fromhex("fffe00000004")
    data[0x10560:0x1056c] = bytes.fromhex("00040008000c001000140018")
    return repair_e38_master_integrity(bytes(data), OS_ID)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_firmware(path: Path) -> tuple[bytes, dict]:
    data = path.read_bytes()
    segments = parse_e38_master_segments(data)
    os_id = segments["segments"][0]["segment_id"]
    if os_id != OS_ID:
        raise ValueError(f"unsupported OS identifier: {os_id!r}")
    if not segments["ranges_contiguous"] or not segments["all_sums_match"] or not segments["all_cvns_match"]:
        raise ValueError("firmware segment layout or integrity checks failed")
    return data, segments


def browse_research(data: bytes) -> list[dict]:
    if digest(data) != ORIGINAL_SHA256:
        raise ValueError("research definitions are restricted to the owner-confirmed image hash")
    document = e38map.parse_xdf(RESEARCH_XDF)
    result = []
    for item in document["items"]:
        title = item["title"]
        if not any(term in title.lower() for term in ("idle", "coast", "recovery")):
            continue
        address, size = item["address"], item["data_size_bytes"]
        if address is None or address < 0 or address + size > len(data):
            raise ValueError(f"invalid research range for {title}")
        axes = []
        for axis in item["axes"]:
            axis = dict(axis)
            node = item["xdf_node"].find(f"XDFAXIS[@id='{axis['id']}']/MATH")
            axis["equation"] = node.get("equation") if node is not None else None
            axes.append(axis)
        result.append({
            "id": item["unique_id"], "title": title, "status": "unresolved; read-only",
            "description": item["description"], "offset": address,
            "rows": item["rows"], "columns": item["columns"], "element_bits": item["element_bits"],
            "type_flags_unverified": item["element_type_flags"],
            "axes_unverified": axes, "raw_hex": data[address:address + size].hex(),
        })
    return result


class Editor:
    def __init__(self, source: bytes):
        if source != synthetic_image():
            raise ValueError("editing is restricted to the exact built-in synthetic fixture")
        self.original = source
        self.data = bytearray(source)
        self.undo_stack: list[tuple[str, int, bytes, bytes]] = []
        self.redo_stack: list[tuple[str, int, bytes, bytes]] = []
        self.history: list[dict] = []

    def values(self, key: str) -> list[dict]:
        definition = BY_KEY[key]
        width = definition.bits // 8
        result = []
        for index in range(definition.rows * definition.columns):
            offset = definition.offset + index * width
            old = int.from_bytes(self.original[offset:offset + width], "big", signed=definition.signed)
            new = int.from_bytes(self.data[offset:offset + width], "big", signed=definition.signed)
            result.append({"row": index // definition.columns, "column": index % definition.columns,
                           "original": str(old * definition.scale), "modified": str(new * definition.scale)})
        return result

    def edit(self, key: str, row: int, column: int, value: str) -> None:
        definition = BY_KEY[key]
        if not 0 <= row < definition.rows or not 0 <= column < definition.columns:
            raise ValueError("cell index out of bounds")
        raw = Fraction(value) / definition.scale
        if raw.denominator != 1:
            raise ValueError("value is not exactly representable")
        width = definition.bits // 8
        try:
            replacement = int(raw).to_bytes(width, "big", signed=definition.signed)
        except OverflowError as exc:
            raise ValueError("value outside storage range") from exc
        offset = definition.offset + (row * definition.columns + column) * width
        before = bytes(self.data[offset:offset + width])
        if before == replacement:
            return
        action = (key, offset, before, replacement)
        self.data[offset:offset + width] = replacement
        self.undo_stack.append(action)
        self.redo_stack.clear()
        self._record("edit", action)

    def _record(self, operation: str, action: tuple[str, int, bytes, bytes]) -> None:
        key, offset, before, after = action
        self.history.append({"operation": operation, "definition": key, "offset": offset,
                             "before": before.hex(), "after": after.hex()})

    def undo(self) -> None:
        if not self.undo_stack:
            raise ValueError("nothing to undo")
        action = self.undo_stack.pop()
        key, offset, before, after = action
        self.data[offset:offset + len(before)] = before
        self.redo_stack.append(action)
        self._record("undo", (key, offset, after, before))

    def redo(self) -> None:
        if not self.redo_stack:
            raise ValueError("nothing to redo")
        action = self.redo_stack.pop()
        key, offset, before, after = action
        self.data[offset:offset + len(after)] = after
        self.undo_stack.append(action)
        self._record("redo", action)

    def corrected(self) -> tuple[bytes, list[dict]]:
        allowed = {offset for d in DEFINITIONS for offset in range(d.offset, d.offset + d.size)}
        if any(a != b and index not in allowed for index, (a, b) in enumerate(zip(self.original, self.data))):
            raise ValueError("unexpected modification outside synthetic calibration cells")
        corrected = repair_e38_master_integrity(bytes(self.data), OS_ID)
        segments = parse_e38_master_segments(self.original)["segments"]
        integrity = {offset for segment in segments for start in (segment["start"], segment["start"] + 0x1E)
                     for offset in range(start, start + 2)}
        if len(corrected) != len(self.original):
            raise ValueError("image size changed")
        changes = []
        for index, (before, after) in enumerate(zip(self.original, corrected)):
            if before != after:
                if index not in allowed and index not in integrity:
                    raise ValueError(f"unexpected change at 0x{index:X}")
                changes.append({"offset": index, "original": before, "modified": after,
                                "kind": "calibration" if index in allowed else "integrity"})
        return corrected, changes


def write_new(path: Path, data: bytes) -> None:
    destination = path.resolve()
    if not destination.is_relative_to(ROOT) or destination == ROOT:
        raise ValueError("output must be inside the isolated workspace")
    with destination.open("xb") as stream:
        stream.write(data)


def synthetic_xdf() -> bytes:
    root = ET.Element("XDFFORMAT", version="1.60")
    header = ET.SubElement(root, "XDFHEADER")
    ET.SubElement(header, "deftitle").text = "SYNTHETIC FIXTURE ONLY - OS label 12624402"
    ET.SubElement(header, "description").text = "Imaginary test addresses; never use with real firmware."
    ET.SubElement(header, "BASEOFFSET", offset="0", subtract="0")
    ET.SubElement(header, "DEFAULTS", datasizeinbits="16", sigdigits="2", outputtype="1",
                  signed="0", lsbfirst="0", float="0")
    ET.SubElement(header, "REGION", type="0xFFFFFFFF", startaddress="0x0",
                  size="0x200000", regionflags="0x0", name="Synthetic fixture", desc="Not firmware")
    for number, d in enumerate(DEFINITIONS):
        node = ET.SubElement(root, "XDFCONSTANT" if not d.x else "XDFTABLE", uniqueid=hex(number))
        ET.SubElement(node, "title").text = d.title
        ET.SubElement(node, "description").text = "Synthetic fixture only."
        parent = node
        if d.x:
            for axis_id, labels, units in (("x", d.x, d.x_units), ("y", d.y, d.y_units)):
                if not labels:
                    continue
                axis = ET.SubElement(node, "XDFAXIS", id=axis_id)
                ET.SubElement(axis, "indexcount").text = str(len(labels))
                ET.SubElement(axis, "units").text = units
                ET.SubElement(axis, "embedinfo", type="0")
                for index, label in enumerate(labels):
                    ET.SubElement(axis, "LABEL", index=str(index), value=label)
                ET.SubElement(ET.SubElement(axis, "MATH", equation="X"), "VAR", id="X")
            parent = ET.SubElement(node, "XDFAXIS", id="z")
        ET.SubElement(parent, "EMBEDDEDDATA", mmedaddress=hex(d.offset),
                      mmedelementsizebits=str(d.bits), mmedrowcount=str(d.rows),
                      mmedcolcount=str(d.columns), mmedmajorstridebits="0",
                      mmedminorstridebits="0", mmedtypeflags="0x01" if d.signed else "0x00")
        ET.SubElement(parent, "units").text = d.units
        equation = f"X*{d.scale.numerator}/{d.scale.denominator}"
        ET.SubElement(ET.SubElement(parent, "MATH", equation=equation), "VAR", id="X")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


class Shell(cmd.Cmd):
    intro = "Synthetic fixture only. Type help for commands; nothing targets real firmware."
    prompt = "synthetic> "

    def __init__(self):
        super().__init__()
        self.editor = Editor(synthetic_image())

    def do_list(self, arg):
        """list: show synthetic definitions and their axes."""
        for d in DEFINITIONS:
            print(f"{d.key}: {d.title}, {d.rows}x{d.columns}, {d.bits}-bit "
                  f"{'signed' if d.signed else 'unsigned'}, scale {d.scale}, {d.units}; "
                  f"x={d.x} {d.x_units}, y={d.y} {d.y_units}")

    def do_show(self, arg):
        """show KEY: compare original and current cells."""
        print(json.dumps(self.editor.values(arg.strip()), indent=2))

    def do_set(self, arg):
        """set KEY ROW COLUMN VALUE: change one synthetic cell, using zero-based indices."""
        key, row, column, value = shlex.split(arg)
        self.editor.edit(key, int(row), int(column), value)

    def do_undo(self, arg):
        """undo: undo the last change."""
        self.editor.undo()

    def do_redo(self, arg):
        """redo: redo the last undone change."""
        self.editor.redo()

    def do_history(self, arg):
        """history: list all edits and undo/redo actions."""
        print(json.dumps(self.editor.history, indent=2))

    def do_report(self, arg):
        """report: show byte changes, including calculated integrity-field changes."""
        _, changes = self.editor.corrected()
        print(json.dumps(changes, indent=2))

    def do_save_report(self, arg):
        """save_report PATH: save the full history and byte report as JSON."""
        paths = shlex.split(arg)
        if len(paths) != 1:
            raise ValueError("supply exactly one output path")
        output, changes = self.editor.corrected()
        report = {"notice": "Synthetic fixture only; not vehicle firmware.",
                  "original_sha256": digest(self.editor.original), "modified_sha256": digest(output),
                  "history": self.editor.history, "changes": changes}
        write_new(Path(paths[0]), (json.dumps(report, indent=2) + "\n").encode("utf-8"))

    def do_export(self, arg):
        """export PATH --correct-checksums: export synthetic bytes; never overwrite a file."""
        parts = shlex.split(arg)
        if len(parts) != 2 or parts[1] != "--correct-checksums":
            raise ValueError("explicit --correct-checksums is required")
        output, _ = self.editor.corrected()
        write_new(Path(parts[0]), output)
        print("Synthetic output written; not vehicle firmware.")

    def do_xdf(self, arg):
        """xdf PATH: export the synthetic-only XDF; never overwrite a file."""
        paths = shlex.split(arg)
        if len(paths) != 1:
            raise ValueError("supply exactly one output path")
        write_new(Path(paths[0]), synthetic_xdf())

    def do_quit(self, arg):
        """quit: exit without writing anything."""
        return True

    do_EOF = do_quit

    def onecmd(self, line):
        try:
            return super().onecmd(line)
        except (ValueError, KeyError, OSError, ZeroDivisionError) as exc:
            print(f"Error: {exc}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect", help="read-only identification and research browsing")
    inspect.add_argument("firmware", type=Path)
    sub.add_parser("synthetic", help="interactive synthetic-only editor")
    args = parser.parse_args(argv)
    try:
        if args.command == "synthetic":
            Shell().cmdloop()
        else:
            data, segments = load_firmware(args.firmware)
            result = {"sha256": digest(data), "os_id": segments["segments"][0]["segment_id"],
                      "integrity": "all six Sum/CVN fields match", "editable": False,
                      "research": browse_research(data) if digest(data) == ORIGINAL_SHA256 else [],
                      "notice": "Read-only; OS and integrity do not prove authenticity or safe calibration."}
            print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError, e38map.MappingError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
