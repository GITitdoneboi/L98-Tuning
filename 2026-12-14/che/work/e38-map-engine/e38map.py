#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Offline evidence catalog and candidate mapper for E38 calibration artifacts."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from fractions import Fraction
from pathlib import Path
from typing import Any, Iterable


VERSION = "0.4.3"
MAX_XDF_MEMBER_BYTES = 20 * 1024 * 1024
TABLE_SEEK_LICENSE = "GPL-3.0"
DATA_TYPES = {
    "UBYTE": (1, False),
    "SBYTE": (1, True),
    "UWORD": (2, False),
    "SWORD": (2, True),
    "UINT32": (4, False),
    "FLOAT32": (4, False),
}


class MappingError(ValueError):
    """Raised for invalid inputs or evidence that cannot safely be interpreted."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def parse_address(value: str | None) -> int | None:
    if not value:
        return None
    value = value.strip()
    try:
        return int(value, 0) if value.lower().startswith("0x") else int(value, 16)
    except ValueError:
        return None


def _text(element: ET.Element, path: str, default: str = "") -> str:
    found = element.find(path)
    return (found.text or "").strip() if found is not None else default


def _os_label(text: str) -> tuple[str | None, str | None]:
    match = re.search(r"\bOS(?:\s+ID)?\s*[:#-]?\s*(\d{6,10})\b", text, re.I)
    if match:
        return match.group(1), "XDF header title/description"
    match = re.search(r"(?<!\d)(\d{6,10})(?!\d)", text)
    if match:
        return match.group(1), "filename or supplied label only"
    return None, None


def _axis_record(axis: ET.Element) -> dict[str, Any]:
    embedded = axis.find("EMBEDDEDDATA")
    labels = [
        {
            "index": label.get("index"),
            "value": label.get("value"),
            "name": label.get("name"),
        }
        for label in axis.findall("LABEL")
    ]
    return {
        "id": axis.get("id"),
        "index_count": _text(axis, "indexcount") or None,
        "units": _text(axis, "units") or None,
        "math": _text(axis, "MATH") or None,
        "labels": labels,
        "embedded_address": (
            parse_address(embedded.get("mmedaddress"))
            if embedded is not None
            else None
        ),
        "embedded_element_bits": (
            embedded.get("mmedelementsizebits") if embedded is not None else None
        ),
        "embedded_data": embedded is not None,
    }


def _cell_data(element: ET.Element) -> ET.Element | None:
    if element.tag == "XDFCONSTANT":
        nodes = element.findall("EMBEDDEDDATA")
    elif element.tag == "XDFTABLE":
        nodes = element.findall("XDFAXIS[@id='z']/EMBEDDEDDATA")
        direct = element.findall("EMBEDDEDDATA")
        if nodes and direct:
            raise MappingError("Table has both direct and Z-axis cell data")
        nodes = nodes or direct
    else:
        raise MappingError(f"Unsupported XDF item type {element.tag!r}")
    if len(nodes) > 1:
        raise MappingError("XDF item has multiple cell-data records")
    return nodes[0] if nodes else None


def _storage_layout(embedded: ET.Element) -> tuple[int, int, int, int]:
    try:
        rows = int(embedded.get("mmedrowcount", "1"), 0)
        columns = int(embedded.get("mmedcolcount", "1"), 0)
        bits = int(embedded.get("mmedelementsizebits", "0"), 0)
        major = int(embedded.get("mmedmajorstridebits", "0"), 0)
        minor = int(embedded.get("mmedminorstridebits", "0"), 0)
    except ValueError as exc:
        raise MappingError("Invalid embedded-data dimensions or strides") from exc
    if rows <= 0 or columns <= 0 or bits <= 0 or bits % 8:
        raise MappingError("Unsupported embedded-data dimensions or element width")
    if major != 0 or minor != 0:
        raise MappingError("Nonzero embedded-data strides are not supported")
    return rows, columns, bits, rows * columns * (bits // 8)


def parse_xdf(path: Path) -> dict[str, Any]:
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise MappingError(f"Cannot parse XDF {path}: {exc}") from exc
    return parse_xdf_bytes(data, str(path.resolve()))


def parse_xdf_bytes(
    data: bytes, source_path: str, container_sha256: str | None = None
) -> dict[str, Any]:
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise MappingError(f"Cannot parse XDF {source_path}: {exc}") from exc
    if root.tag != "XDFFORMAT":
        raise MappingError(f"Unsupported XDF root element {root.tag!r}: {source_path}")

    header = root.find("XDFHEADER")
    base = header.find("BASEOFFSET") if header is not None else None
    if base is not None and parse_address(base.get("offset")) != 0:
        raise MappingError("Nonzero or invalid XDF base offsets are not supported")
    title = _text(header, "deftitle") if header is not None else ""
    description = _text(header, "description") if header is not None else ""
    os_id, os_source = _os_label(f"{title} {description}")
    if os_source is None:
        os_id, os_source = _os_label(Path(source_path.split("!", 1)[-1]).name)

    items: list[dict[str, Any]] = []
    for element in list(root):
        if element.tag not in ("XDFTABLE", "XDFCONSTANT"):
            continue
        embedded = _cell_data(element)
        if embedded is None:
            raise MappingError(f"XDF item has no recognized cell data: {_text(element, 'title')}")
        row_count, col_count, element_bits, size_bytes = _storage_layout(embedded)
        item_title = _text(element, "title", element.get("title", ""))
        item_id = element.get("uniqueid") or element.get("id")
        items.append(
            {
                "kind": "table" if element.tag == "XDFTABLE" else "constant",
                "unique_id": item_id,
                "title": item_title,
                "description": _text(element, "description"),
                "category": _text(element, "CATEGORY") or None,
                "address": parse_address(embedded.get("mmedaddress")),
                "rows": row_count,
                "columns": col_count,
                "element_bits": element_bits or None,
                "element_type_flags": embedded.get("mmedtypeflags"),
                "data_size_bytes": size_bytes,
                "axes": [_axis_record(axis) for axis in element.findall("XDFAXIS")],
                "xdf_node": element,
            }
        )

    return {
        "path": source_path,
        "sha256": sha256_bytes(data),
        "size_bytes": len(data),
        "container_sha256": container_sha256,
        "format": "TunerPro XDF",
        "title": title,
        "license_claim_in_header": (
            "GPLv3" if "GPLv3" in description or "GPLv3" in title else None
        ),
        "os_id": os_id,
        "os_id_evidence": os_source,
        "calibration_segment": None,
        "segment_evidence": "not declared by this XDF",
        "items": items,
    }


def _read_xdf_members(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    warnings = []
    try:
        archive = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as exc:
        return [], [f"{path}: cannot read ZIP archive: {exc}"]
    records = []
    with archive:
        container_sha = sha256_file(path)
        for info in archive.infolist():
            if not info.filename.lower().endswith(".xdf") or info.is_dir():
                continue
            if info.file_size > MAX_XDF_MEMBER_BYTES:
                warnings.append(
                    f"{path}!{info.filename}: skipped XDF member above "
                    f"{MAX_XDF_MEMBER_BYTES} byte limit"
                )
                continue
            try:
                with archive.open(info) as member:
                    data = member.read(MAX_XDF_MEMBER_BYTES + 1)
            except (OSError, RuntimeError, zipfile.BadZipFile) as exc:
                warnings.append(f"{path}!{info.filename}: cannot read member: {exc}")
                continue
            if len(data) > MAX_XDF_MEMBER_BYTES:
                warnings.append(
                    f"{path}!{info.filename}: decompressed XDF member exceeds "
                    f"{MAX_XDF_MEMBER_BYTES} byte limit"
                )
                continue
            source = f"{path.resolve()}!{info.filename}"
            try:
                record = parse_xdf_bytes(data, source, container_sha)
            except MappingError as exc:
                warnings.append(str(exc))
                continue
            record["format"] = "TunerPro XDF (ZIP member)"
            records.append(record)
    return records, warnings


def _iter_xdf_sources(root: Path) -> Iterable[dict[str, Any]]:
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() == ".xdf":
            try:
                yield parse_xdf(path)
            except MappingError:
                continue
        elif path.suffix.lower() == ".zip":
            records, _ = _read_xdf_members(path)
            yield from records


def _parse_table_seek(path: Path) -> dict[str, Any]:
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        raise MappingError(f"Cannot parse XML reference {path}: {exc}") from exc
    if root.tag != "ArrayOfTableSeek":
        raise MappingError(f"Not a UniversalPatcher TableSeek XML: {path}")

    rules = []
    for index, item in enumerate(root.findall("TableSeek")):
        rules.append(
            {
                "rule_index": index,
                "name": _text(item, "Name"),
                "description": _text(item, "Description"),
                "search": _text(item, "SearchStr"),
                "validation_search": _text(item, "ValidationSearchStr"),
                "rows": int(_text(item, "Rows", "0") or "0"),
                "columns": int(_text(item, "Columns", "0") or "0"),
                "row_headers": _text(item, "RowHeaders"),
                "column_headers": _text(item, "ColHeaders"),
                "math": _text(item, "Math"),
                "data_type": _text(item, "DataType"),
                "offset": int(_text(item, "Offset", "0") or "0"),
                "conditional_offset": _text(item, "ConditionalOffset").lower()
                == "true",
                "signed_offset": _text(item, "SignedOffset").lower() == "true",
                "msb": _text(item, "MSB", "true").lower() != "false",
                "row_major": _text(item, "RowMajor", "true").lower() != "false",
                "use_hit": _text(item, "UseHit", "1"),
                "range": _text(item, "Range"),
                "segments": _text(item, "Segments"),
                "declared_units": _text(item, "Units"),
            }
        )
    return {
        "path": str(path.resolve()),
        "sha256": sha256_file(path),
        "size_bytes": path.stat().st_size,
        "format": "UniversalPatcher TableSeek rules",
        "license": TABLE_SEEK_LICENSE,
        "os_id": None,
        "os_id_evidence": "not declared by source",
        "calibration_segment": None,
        "segment_evidence": "rule-specific segment IDs require a separate segment map",
        "rules": rules,
    }


def _binary_record(path: Path) -> dict[str, Any]:
    os_id, os_source = _os_label(path.name)
    return {
        "path": str(path.resolve()),
        "sha256": sha256_file(path),
        "size_bytes": path.stat().st_size,
        "format": "raw binary image; container/segment metadata not inferred",
        "os_id": os_id,
        "os_id_evidence": os_source,
        "calibration_segment": None,
        "segment_evidence": "no segment manifest supplied",
    }


def build_catalog(root: Path, references: Iterable[Path] = ()) -> dict[str, Any]:
    if not root.is_dir():
        raise MappingError(f"Input root does not exist or is not a directory: {root}")
    xdfs: list[dict[str, Any]] = []
    binaries: list[dict[str, Any]] = []
    table_seek: list[dict[str, Any]] = []
    archive_warnings: list[str] = []
    zip_archives = 0

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        if suffix == ".xdf":
            xdfs.append(parse_xdf(path))
        elif suffix == ".bin":
            binaries.append(_binary_record(path))
        elif suffix == ".zip":
            zip_archives += 1
            records, warnings = _read_xdf_members(path)
            xdfs.extend(records)
            archive_warnings.extend(warnings)
        elif suffix == ".xml":
            try:
                root_element = ET.parse(path).getroot()
            except (ET.ParseError, OSError):
                continue
            if root_element.tag == "ArrayOfTableSeek":
                table_seek.append(_parse_table_seek(path))

    for path in references:
        try:
            root_element = ET.parse(path).getroot()
        except (ET.ParseError, OSError) as exc:
            raise MappingError(f"Cannot read reference {path}: {exc}") from exc
        if root_element.tag == "ArrayOfTableSeek":
            if not any(record["sha256"] == sha256_file(path) for record in table_seek):
                table_seek.append(_parse_table_seek(path))

    groups: dict[str, dict[str, Any]] = {}
    for record in binaries:
        key = record["os_id"] or "unknown"
        group = groups.setdefault(
            key, {"binary_count": 0, "sha256s": [], "segments": {"unknown": 0}}
        )
        group["binary_count"] += 1
        group["sha256s"].append(record["sha256"])
        group["segments"]["unknown"] += 1
    unique_descriptors = {
        sha256_bytes(
            json.dumps(
                {
                    "kind": item["kind"],
                    "unique_id": item["unique_id"],
                    "title": item["title"],
                    "rows": item["rows"],
                    "columns": item["columns"],
                    "element_bits": item["element_bits"],
                    "axis_signature": _axis_signature(item),
                },
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        )
        for xdf in xdfs
        for item in xdf["items"]
    }

    return {
        "schema_version": 1,
        "engine_version": VERSION,
        "input_root": str(root.resolve()),
        "inventory_limit": (
            "Only files under the supplied root and explicit references are indexed."
        ),
        "summary": {
            "xdf_files": len(xdfs),
            "unique_xdf_item_descriptors": len(unique_descriptors),
            "zip_archives": zip_archives,
            "archive_warnings": len(archive_warnings),
            "xdf_tables": sum(
                item["kind"] == "table" for xdf in xdfs for item in xdf["items"]
            ),
            "xdf_constants": sum(
                item["kind"] == "constant" for xdf in xdfs for item in xdf["items"]
            ),
            "binary_files": len(binaries),
            "table_seek_files": len(table_seek),
            "table_seek_rules": sum(len(entry["rules"]) for entry in table_seek),
            "binary_groups_by_labeled_os": groups,
        },
        "xdf_files": [
            {key: value for key, value in xdf.items() if key != "items"}
            | {
                "items": [
                    {key: value for key, value in item.items() if key != "xdf_node"}
                    for item in xdf["items"]
                ]
            }
            for xdf in xdfs
        ],
        "binaries": binaries,
        "table_seek_files": table_seek,
        "archive_warnings": archive_warnings,
    }


def _compile_pattern(text: str) -> tuple[re.Pattern[bytes], list[dict[str, Any]]]:
    tokens = text.strip().split()
    if not tokens:
        raise MappingError("Empty signature")
    parts: list[bytes] = []
    token_info: list[dict[str, Any]] = []
    for index, token in enumerate(tokens):
        if token.startswith(("+", "-")):
            raise MappingError("relative pointer-jump suffixes are unsupported")
        if ("@" in token or "*" in token) and any(
            char not in "rkxy@#*" for char in token
        ):
            raise MappingError(f"Unsupported mixed wildcard token {token!r}")
        markers = [char for char in token if char in "rkxy@#"]
        payload = "".join(char for char in token if char not in "rkxy@#*")
        wildcard_only = not payload and any(char in token for char in "@#*")
        if wildcard_only:
            value = None
            parts.append(b".")
        elif re.fullmatch(r"[0-9a-fA-F]{2}", payload):
            value = int(payload, 16)
            parts.append(re.escape(bytes((value,))))
        else:
            raise MappingError(f"Unsupported signature token {token!r}")
        token_info.append(
            {
                "index": index,
                "raw": token,
                "markers": markers,
                "value": value,
                "wildcard": value is None,
            }
        )
    return re.compile(b"".join(parts), re.DOTALL), token_info


def _ranges_for_rule(rule: dict[str, Any], image_size: int) -> list[tuple[int, int]]:
    raw = rule.get("range", "").strip()
    if not raw:
        return [(0, image_size)]
    ranges = []
    for group in raw.split(","):
        parts = group.strip().split("-")
        if len(parts) != 2:
            raise MappingError(f"Unsupported rule address range {group!r}")
        start, end = (parse_address(part) for part in parts)
        if start is None or end is None or start >= end:
            raise MappingError(f"Invalid rule address range {group!r}")
        ranges.append((max(0, start), min(image_size, end)))
    return ranges


def _segment_ranges(
    rule: dict[str, Any],
    image_size: int,
    segment_map: dict[str, Any] | None,
) -> tuple[list[tuple[int, int]], str | None]:
    if not rule.get("segments", "").strip():
        return _ranges_for_rule(rule, image_size), None
    if segment_map is None:
        return [], "rule requires segment IDs, but no segment map was supplied"
    ranges: list[tuple[int, int]] = []
    for segment_id in rule["segments"].split(","):
        entry = segment_map.get(segment_id.strip())
        if not isinstance(entry, dict):
            return [], f"segment ID {segment_id.strip()} is not mapped"
        start, end = entry.get("start"), entry.get("end")
        if not isinstance(start, int) or not isinstance(end, int) or start >= end:
            return [], f"segment ID {segment_id.strip()} has an invalid range"
        ranges.append((max(0, start), min(image_size, end)))
    return ranges, None


def _find_matches(
    data: bytes, pattern: re.Pattern[bytes], ranges: list[tuple[int, int]]
) -> list[int]:
    found: list[int] = []
    for start, end in ranges:
        for match in pattern.finditer(data, start, end):
            found.append(match.start())
    return sorted(set(found))


def _validation_matches(data: bytes, address: int, text: str) -> bool:
    if not text.strip():
        return True
    for validation in text.split(","):
        if validation.count("@") != 4:
            raise MappingError("validation signature must contain exactly four @ markers")
        for candidate in (address, address + 0x10000):
            if candidate > 0xFFFFFFFF:
                continue
            address_hex = f"{candidate:08X}"
            address_bytes = [address_hex[i : i + 2] for i in range(0, 8, 2)]
            cursor = 0
            tokens: list[str] = []
            for token in validation.strip().split():
                if token == "@":
                    tokens.append(address_bytes[cursor])
                    cursor += 1
                else:
                    tokens.append(token)
            try:
                pattern, _ = _compile_pattern(" ".join(tokens))
            except MappingError:
                continue
            if _find_matches(data, pattern, [(0, len(data))]):
                return True
    return False


def _resolve_rule_address(
    image: bytes,
    match_address: int,
    token_info: list[dict[str, Any]],
    rule: dict[str, Any],
) -> tuple[int | None, dict[str, Any]]:
    hash_positions = [
        item["index"] for item in token_info if "#" in item["markers"]
    ]
    at_positions = [item["index"] for item in token_info if "@" in item["markers"]]
    wildcard_positions = [item["index"] for item in token_info if item["wildcard"]]
    evidence: dict[str, Any] = {
        "signature_file_offset": match_address,
        "address_encoding": None,
    }
    if hash_positions:
        address = match_address + hash_positions[0]
        evidence["address_encoding"] = "rule # marker relative to signature"
    else:
        positions = at_positions or wildcard_positions[:4]
        if len(positions) in (2, 4):
            if match_address + max(positions) >= len(image):
                return None, {**evidence, "address_error": "operand is out of bounds"}
            raw = bytes(image[match_address + pos] for pos in positions)
            if rule.get("msb", True):
                address = int.from_bytes(raw, "big")
            else:
                address = int.from_bytes(raw, "little")
            evidence["address_encoding"] = (
                "MSB " if rule.get("msb", True) else "LSB "
            ) + f"{len(positions) * 8}-bit operand in signature"
            evidence["raw_address_operand"] = raw.hex()
            if rule.get("conditional_offset") or rule.get("signed_offset"):
                if len(positions) != 4:
                    return None, {
                        **evidence,
                        "address_error": "conditional/signed offset requires 4 operand bytes",
                    }
                high_word = int.from_bytes(
                    image[match_address + positions[2] : match_address + positions[3] + 1],
                    "big",
                )
                threshold = 0x5000 if rule.get("conditional_offset") else 0x8000
                if high_word > threshold:
                    address -= 0x10000
                    evidence["conditional_sign_adjustment"] = "-0x10000"
        else:
            offset = match_address + len(token_info)
            if offset + 4 > len(image):
                return None, {
                    **evidence,
                    "address_error": "post-signature 32-bit pointer is out of bounds",
                }
            address = int.from_bytes(image[offset : offset + 4], "big")
            evidence["address_encoding"] = "MSB 32-bit pointer immediately after signature"
            if wildcard_positions:
                return None, {
                    **evidence,
                    "address_error": "unsupported number of wildcard address bytes",
                }

    address += int(rule.get("offset", 0))
    evidence["rule_offset"] = int(rule.get("offset", 0))
    evidence["resolved_address"] = address
    return address, evidence


def _dynamic_dimensions(
    image: bytes, match: int, token_info: list[dict[str, Any]], rule: dict[str, Any]
) -> tuple[int, int]:
    rows = int(rule.get("rows", 0))
    columns = int(rule.get("columns", 0))
    for token in token_info:
        address = match + token["index"]
        if address >= len(image):
            continue
        if any(marker in token["markers"] for marker in ("r", "x")) and rows == 0:
            rows = image[address]
        if any(marker in token["markers"] for marker in ("k", "y")) and columns == 0:
            columns = image[address]
    return rows, columns


def _parse_use_hits(value: str) -> set[int]:
    hits: set[int] = set()
    for part in value.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            left, right = part.split("-", 1)
            start, end = int(left), int(right)
            if end < start or end - start > 1000:
                raise MappingError(f"Invalid UseHit range {part!r}")
            hits.update(range(start, end + 1))
        else:
            hits.add(int(part))
    return hits or {1}


def _xdf_reference_hits(
    xdf_root: Path | None, address: int, rows: int, columns: int
) -> list[dict[str, Any]]:
    if xdf_root is None or not xdf_root.exists():
        return []
    matches = []
    seen = set()
    for definition in _iter_xdf_sources(xdf_root):
        for item in definition["items"]:
            if item["address"] == address and item["rows"] == rows and item["columns"] == columns:
                key = (definition["sha256"], item["unique_id"], item["title"])
                if key in seen:
                    continue
                seen.add(key)
                matches.append(
                    {
                        "xdf_path": definition["path"],
                        "xdf_sha256": definition["sha256"],
                        "item_id": item["unique_id"],
                        "title": item["title"],
                        "note": "same address and dimensions; this is corroboration, not independent validation",
                    }
                )
    return matches


def scan_table_seek(
    binary_path: Path,
    rules_path: Path,
    *,
    os_id: str | None = None,
    segment_map: dict[str, Any] | None = None,
    xdf_root: Path | None = None,
) -> dict[str, Any]:
    image = binary_path.read_bytes()
    rule_file = _parse_table_seek(rules_path)
    results = []
    for rule in rule_file["rules"]:
        record: dict[str, Any] = {
            "rule_index": rule["rule_index"],
            "name": rule["name"],
            "source_rule_sha256": rule_file["sha256"],
            "source_license": rule_file["license"],
            "rule_os_id": None,
            "target_os_id": os_id or "unknown",
            "target_os_id_evidence": "explicit command-line label" if os_id else "unknown",
            "target_segment": None,
            "signature_match_count": 0,
            "candidates": [],
            "status": "unresolved",
            "interpretation": "signature-based candidate only; not PowerPC disassembly or data-flow proof",
        }
        if not rule["search"].strip():
            record["status"] = "not_searchable"
            record["reason"] = "rule has no search signature"
            results.append(record)
            continue
        try:
            pattern, token_info = _compile_pattern(rule["search"])
            ranges, blocked = _segment_ranges(rule, len(image), segment_map)
            if blocked:
                record["status"] = "blocked_unresolved_segment_scope"
                record["reason"] = blocked
                record["signature_match_count"] = len(
                    _find_matches(image, pattern, [(0, len(image))])
                )
                results.append(record)
                continue
            matches = _find_matches(image, pattern, ranges)
            record["signature_match_count"] = len(matches)
            eligible = []
            for match_address in matches:
                if rule["validation_search"] and not _validation_matches(
                    image, match_address, rule["validation_search"]
                ):
                    continue
                address, address_evidence = _resolve_rule_address(
                    image, match_address, token_info, rule
                )
                rows, columns = _dynamic_dimensions(
                    image, match_address, token_info, rule
                )
                size, _signed = DATA_TYPES.get(rule["data_type"], (None, None))
                bounds_ok = (
                    address is not None
                    and rows > 0
                    and columns > 0
                    and size is not None
                    and 0 <= address
                    and address + rows * columns * size <= len(image)
                )
                evidence = {
                    **address_evidence,
                    "rows": rows,
                    "columns": columns,
                    "data_type": rule["data_type"],
                    "data_size_bytes": (
                        rows * columns * size if size is not None else None
                    ),
                    "in_file_bounds": bounds_ok,
                }
                if bounds_ok:
                    payload = image[address : address + rows * columns * size]
                    evidence["payload_sha256"] = sha256_bytes(payload)
                    evidence["context_before_hex"] = image[max(0, address - 16) : address].hex()
                    evidence["context_after_hex"] = image[
                        address + len(payload) : address + len(payload) + 16
                    ].hex()
                    evidence["same_address_xdf_references"] = _xdf_reference_hits(
                        xdf_root, address, rows, columns
                    )
                eligible.append(evidence)
            wanted = _parse_use_hits(rule["use_hit"])
            for hit_number, evidence in enumerate(eligible, start=1):
                evidence["hit_number"] = hit_number
                evidence["selected_by_rule_use_hit"] = hit_number in wanted
                record["candidates"].append(evidence)
            if not matches:
                record["reason"] = "signature not found in searched range"
            elif not eligible:
                record["reason"] = (
                    "matches did not pass validation, resolve an address, and fit in the image"
                )
            elif len(eligible) != 1 or len(matches) != 1:
                record["status"] = "ambiguous_candidate"
                record["reason"] = "multiple signature or address candidates; no automatic choice"
            else:
                record["status"] = "candidate"
                record["reason"] = "single pattern-derived location; independent validation required"
        except (MappingError, ValueError, IndexError) as exc:
            record["status"] = "unsupported_rule"
            record["reason"] = str(exc)
        results.append(record)

    return {
        "schema_version": 1,
        "engine_version": VERSION,
        "operation": "table_seek_signature_scan",
        "binary": {
            "path": str(binary_path.resolve()),
            "sha256": sha256_bytes(image),
            "size_bytes": len(image),
            "os_id_label": os_id or "unknown",
            "os_id_evidence": "explicit command-line label" if os_id else "unknown",
            "segment_map_supplied": segment_map is not None,
        },
        "reference": {
            "path": str(rules_path.resolve()),
            "sha256": rule_file["sha256"],
            "license": rule_file["license"],
            "rule_count": len(rule_file["rules"]),
        },
        "summary": {
            "rules": len(results),
            "candidate_rules": sum(r["status"] == "candidate" for r in results),
            "ambiguous_rules": sum(r["status"] == "ambiguous_candidate" for r in results),
            "blocked_segment_rules": sum(
                r["status"] == "blocked_unresolved_segment_scope" for r in results
            ),
            "unsupported_rules": sum(r["status"] == "unsupported_rule" for r in results),
        },
        "rules": results,
    }


def _all_occurrences(data: bytes, pattern: bytes, limit: int = 1000) -> tuple[list[int], bool]:
    if not pattern:
        return [], False
    found: list[int] = []
    start = 0
    while len(found) < limit:
        position = data.find(pattern, start)
        if position < 0:
            break
        found.append(position)
        start = position + 1
    return found, len(found) == limit and data.find(pattern, start) >= 0


def _axis_signature(item: dict[str, Any]) -> str:
    selected = []
    for axis in item["axes"]:
        selected.append(
            {
                "id": axis["id"],
                "index_count": axis["index_count"],
                "units": axis["units"],
                "labels": [label["value"] for label in axis["labels"]],
            }
        )
    return sha256_bytes(
        json.dumps(selected, sort_keys=True, separators=(",", ":")).encode("utf-8")
    )


def _relocation_candidates(
    source_payload: bytes,
    source_image: bytes,
    target: bytes,
    width: int,
    source_address: int,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if source_image == target:
        before_size = min(16, source_address)
        after_size = min(
            16, len(source_image) - (source_address + len(source_payload))
        )
        return [
            {
                "target_offset": source_address,
                "exact_payload": True,
                "matching_anchor_count": 0,
                "anchor_count": 0,
                "equal_cell_fraction": 1.0,
                "equal_byte_fraction": 1.0,
                "context_before_equal_bytes": before_size,
                "context_before_total_bytes": before_size,
                "context_after_equal_bytes": after_size,
                "context_after_total_bytes": after_size,
                "same_whole_image": True,
            }
        ], {
            "same_image_shortcut": True,
            "exact_occurrence_limit": 500,
            "exact_occurrences_truncated": False,
            "anchors": [],
            "search_limited": True,
            "note": "Same-image shortcut did not search for other occurrences.",
        }
    exact, exact_truncated = _all_occurrences(target, source_payload, limit=500)
    candidate_starts: set[int] = set(exact)
    anchor_positions = sorted(
        {
            0,
            max(0, (len(source_payload) // width) // 4),
            max(0, (len(source_payload) // width) // 2),
            max(0, 3 * (len(source_payload) // width) // 4),
            max(0, len(source_payload) // width - 1),
        }
    )
    anchor_hits: dict[int, set[int]] = {}
    anchor_info = []
    for cell_index in anchor_positions:
        anchor = source_payload[cell_index * width : (cell_index + 1) * width]
        if not anchor or anchor == bytes(width):
            anchor_info.append(
                {"cell_index": cell_index, "skipped_reason": "empty or zero anchor"}
            )
            continue
        occurrences, truncated = _all_occurrences(target, anchor, limit=1000)
        anchor_info.append(
            {
                "cell_index": cell_index,
                "occurrences_returned": len(occurrences),
                "occurrence_limit": 1000,
                "occurrences_truncated": truncated,
                "skipped_reason": (
                    "occurrence limit reached" if len(occurrences) >= 1000 else None
                ),
            }
        )
        if len(occurrences) >= 1000:
            continue
        for occurrence in occurrences:
            start = occurrence - cell_index * width
            if start >= 0 and start + len(source_payload) <= len(target):
                anchor_hits.setdefault(start, set()).add(cell_index)

    required_anchors = min(3, len(anchor_positions))
    candidate_starts.update(
        start
        for start, hits in anchor_hits.items()
        if len(hits) >= required_anchors
    )
    candidates = []
    cells = len(source_payload) // width
    for start in sorted(candidate_starts):
        candidate_payload = target[start : start + len(source_payload)]
        if len(candidate_payload) != len(source_payload):
            continue
        same_cells = sum(
            source_payload[index : index + width]
            == candidate_payload[index : index + width]
            for index in range(0, len(source_payload), width)
        )
        before_source = source_address
        before_target = start
        before_size = min(16, before_source, before_target)
        after_source = source_address + len(source_payload)
        after_target = start + len(source_payload)
        after_size = min(
            16,
            len(source_image) - after_source,
            len(target) - after_target,
        )
        before_source_bytes = source_image[
            before_source - before_size : before_source
        ]
        before_target_bytes = target[before_target - before_size : before_target]
        after_source_bytes = source_image[
            after_source : after_source + after_size
        ]
        after_target_bytes = target[after_target : after_target + after_size]
        before_equal = sum(
            left == right
            for left, right in zip(before_source_bytes, before_target_bytes)
        )
        after_equal = sum(
            left == right
            for left, right in zip(after_source_bytes, after_target_bytes)
        )
        candidates.append(
            {
                "target_offset": start,
                "exact_payload": candidate_payload == source_payload,
                "matching_anchor_count": len(anchor_hits.get(start, set())),
                "anchor_count": len(anchor_positions),
                "equal_cell_fraction": (same_cells / cells) if cells else 0.0,
                "equal_byte_fraction": sum(
                    a == b for a, b in zip(source_payload, candidate_payload)
                )
                / len(source_payload),
                "context_before_equal_bytes": before_equal,
                "context_before_total_bytes": before_size,
                "context_after_equal_bytes": after_equal,
                "context_after_total_bytes": after_size,
            }
        )
    return candidates, {
        "same_image_shortcut": False,
        "exact_occurrence_limit": 500,
        "exact_occurrences_returned": len(exact),
        "exact_occurrences_truncated": exact_truncated,
        "anchors": anchor_info,
        "search_limited": exact_truncated or any(
            anchor.get("skipped_reason") for anchor in anchor_info
        ),
        "note": "Approximate matching only considers selected anchors, not every possible location.",
    }


def locate_relocations(
    source_xdf_path: Path,
    source_bin_path: Path,
    target_bin_path: Path,
    *,
    target_os_id: str | None = None,
) -> dict[str, Any]:
    source_xdf = parse_xdf(source_xdf_path)
    source_bin = source_bin_path.read_bytes()
    target_bin = target_bin_path.read_bytes()
    results = []
    for item in source_xdf["items"]:
        address = item["address"]
        size = item["data_size_bytes"]
        bits = item["element_bits"]
        if address is None or size is None or bits is None or bits % 8:
            continue
        if address < 0 or address + size > len(source_bin):
            continue
        width = bits // 8
        if width <= 0 or size % width:
            continue
        payload = source_bin[address : address + size]
        candidates, search = _relocation_candidates(
            payload, source_bin, target_bin, width, address
        )
        if candidates:
            candidates.sort(
                key=lambda candidate: (
                    candidate["exact_payload"],
                    candidate["matching_anchor_count"],
                    candidate["equal_cell_fraction"],
                    candidate["equal_byte_fraction"],
                ),
                reverse=True,
            )
        candidate_id_base = {
            "source_xdf_sha256": source_xdf["sha256"],
            "source_bin_sha256": sha256_bytes(source_bin),
            "target_bin_sha256": sha256_bytes(target_bin),
            "source_unique_id": item["unique_id"],
            "source_address": address,
        }
        for candidate in candidates:
            candidate["candidate_id"] = sha256_bytes(
                json.dumps(
                    {
                        **candidate_id_base,
                        "target_offset": candidate["target_offset"],
                    },
                    sort_keys=True,
                ).encode("utf-8")
            )[:24]
            candidate["ambiguous"] = len(candidates) > 1 or search["search_limited"]
            candidate["status"] = "candidate"
            candidate["automated_evidence"] = [
                "source XDF structure and source-image bytes",
                "target byte payload/anchor similarity",
                "source XDF axis metadata recorded; target axes are not independently known",
            ]
        results.append(
            {
                "source_unique_id": item["unique_id"],
                "source_title": item["title"],
                "source_kind": item["kind"],
                "source_address": address,
                "source_shape": [item["rows"], item["columns"]],
                "source_element_bits": bits,
                "source_axis_signature": _axis_signature(item),
                "source_axes": item["axes"],
                "source_payload_sha256": sha256_bytes(payload),
                "source_data_size_bytes": size,
                "status": "candidate" if candidates else "unresolved",
                "candidate_count": len(candidates),
                "candidates": candidates,
                "search": search,
                "human_review_required": True,
            }
        )
    return {
        "schema_version": 2,
        "engine_version": VERSION,
        "operation": "xdf_to_binary_relocation_candidates",
        "source_xdf": {
            "path": str(source_xdf_path.resolve()),
            "sha256": source_xdf["sha256"],
            "os_id_label": source_xdf["os_id"] or "unknown",
            "os_id_evidence": source_xdf["os_id_evidence"],
        },
        "source_binary": {
            "path": str(source_bin_path.resolve()),
            "sha256": sha256_bytes(source_bin),
            "size_bytes": len(source_bin),
        },
        "target_binary": {
            "path": str(target_bin_path.resolve()),
            "sha256": sha256_bytes(target_bin),
            "size_bytes": len(target_bin),
            "os_id_label": target_os_id or "unknown",
            "os_id_evidence": "explicit command-line label" if target_os_id else "unknown",
            "calibration_segment": None,
        },
        "summary": {
            "source_items_in_range": len(results),
            "items_with_candidates": sum(r["candidate_count"] > 0 for r in results),
            "items_unresolved": sum(r["candidate_count"] == 0 for r in results),
            "items_with_search_limits": sum(r["search"]["search_limited"] for r in results),
            "verified_mappings": 0,
            "note": "automatic matches are candidates; no independent ground truth was supplied",
        },
        "items": results,
    }


def _find_item_in_xdf(root: ET.Element, unique_id: str) -> ET.Element | None:
    matches = [
        child for child in list(root)
        if child.tag in ("XDFTABLE", "XDFCONSTANT") and (
            child.get("uniqueid") == unique_id or child.get("id") == unique_id
        )
    ]
    if len(matches) > 1:
        raise MappingError("Source XDF item ID is not unique")
    return matches[0] if matches else None


def _has_evidence(value: Any) -> bool:
    return (
        isinstance(value, list)
        and bool(value)
        and all(
            isinstance(entry, dict)
            and isinstance(entry.get("reference"), str)
            and bool(entry["reference"].strip())
            for entry in value
        )
    )


def export_reviewed_xdf(
    analysis_path: Path,
    source_xdf_path: Path,
    target_bin_path: Path,
    candidate_id: str,
    review_path: Path,
    output_path: Path,
) -> None:
    analysis = json.loads(analysis_path.read_text(encoding="utf-8"))
    review = json.loads(review_path.read_text(encoding="utf-8"))
    source_sha = sha256_file(source_xdf_path)
    target_sha = sha256_file(target_bin_path)

    if review.get("status") != "verified":
        raise MappingError("XDF export requires a human review manifest with status 'verified'")
    if not review.get("reviewer") or not review.get("reviewed_at"):
        raise MappingError("reviewer and reviewed_at are required")
    if not review.get("target_os_id") or not review.get("target_segment_id"):
        raise MappingError("target OS and calibration-segment IDs must be supplied by the reviewer")
    if not _has_evidence(review.get("independent_evidence")):
        raise MappingError("at least one independent evidence reference is required")
    if review.get("source_xdf_sha256") != source_sha:
        raise MappingError("review manifest does not match the source XDF hash")
    if review.get("target_bin_sha256") != target_sha:
        raise MappingError("review manifest does not match the target BIN hash")
    if analysis.get("schema_version") != 2 or analysis.get("engine_version") != VERSION:
        raise MappingError("stale or unsupported analysis; regenerate with the current engine")
    if (
        analysis.get("operation") != "xdf_to_binary_relocation_candidates"
        or analysis.get("source_xdf", {}).get("sha256") != source_sha
        or analysis.get("target_binary", {}).get("sha256") != target_sha
    ):
        raise MappingError("analysis does not match the source XDF and target BIN")

    selected = None
    for item in analysis.get("items", []):
        for candidate in item.get("candidates", []):
            if candidate.get("candidate_id") == candidate_id:
                selected = (item, candidate)
                break
    if selected is None:
        raise MappingError("candidate ID is not present in the analysis file")
    source_item, candidate = selected
    if source_item.get("status") != "candidate" or candidate.get("status") != "candidate":
        raise MappingError("only a candidate with an XDF source item can be reviewed for export")
    search = source_item.get("search")
    all_candidates = source_item.get("candidates")
    if (
        not isinstance(search, dict)
        or type(search.get("search_limited")) is not bool
        or not isinstance(all_candidates, list)
        or source_item.get("candidate_count") != len(all_candidates)
        or type(candidate.get("ambiguous")) is not bool
    ):
        raise MappingError("analysis lacks complete search metadata")
    if (candidate["ambiguous"] or len(all_candidates) > 1 or search["search_limited"]) and review.get("ambiguity_resolved") is not True:
        raise MappingError("ambiguous match requires ambiguity_resolved=true in the review manifest")
    if search["search_limited"] and review.get("search_limits_reviewed") is not True:
        raise MappingError("limited search requires search_limits_reviewed=true and independent evidence")
    address = candidate.get("target_offset")
    if type(address) is not int or address < 0:
        raise MappingError("candidate has no valid target file offset")
    if review.get("candidate_id") != candidate_id:
        raise MappingError("review manifest candidate ID mismatch")
    if output_path.resolve() in (source_xdf_path.resolve(), target_bin_path.resolve()):
        raise MappingError("output must not overwrite the source XDF or a calibration binary")
    if output_path.exists():
        raise MappingError(f"refusing to overwrite existing output: {output_path}")

    parse_xdf(source_xdf_path)
    root = ET.parse(source_xdf_path).getroot()
    selected_node = _find_item_in_xdf(root, str(source_item["source_unique_id"]))
    if selected_node is None:
        raise MappingError("source XDF item ID was not found")
    if any(link.get("index") != "0" for link in selected_node.iter("DALINK")):
        raise MappingError("non-default XDF links require separate review and are not supported")
    embedded = _cell_data(selected_node)
    if embedded is None:
        raise MappingError("source XDF item has no embedded-data address")
    rows, columns, bits, size = _storage_layout(embedded)
    if (
        parse_address(embedded.get("mmedaddress")) != source_item.get("source_address")
        or source_item.get("source_shape") != [rows, columns]
        or source_item.get("source_element_bits") != bits
        or source_item.get("source_data_size_bytes") != size
    ):
        raise MappingError("analysis source item does not match its XDF cell layout")
    expected_id = sha256_bytes(
        json.dumps(
            {
                "source_xdf_sha256": source_sha,
                "source_bin_sha256": analysis.get("source_binary", {}).get("sha256"),
                "target_bin_sha256": target_sha,
                "source_unique_id": source_item.get("source_unique_id"),
                "source_address": source_item.get("source_address"),
                "target_offset": address,
            },
            sort_keys=True,
        ).encode("utf-8")
    )[:24]
    if candidate_id != expected_id:
        raise MappingError("candidate ID does not bind the selected source and target addresses")
    target_size = target_bin_path.stat().st_size
    if address + size > target_size:
        raise MappingError("candidate cell range exceeds the target binary")

    axis_nodes: dict[str, ET.Element] = {}
    for axis in selected_node.findall("XDFAXIS"):
        embedded_nodes = axis.findall("EMBEDDEDDATA")
        if not embedded_nodes or axis.get("id") == "z":
            continue
        if len(embedded_nodes) != 1:
            raise MappingError("axis has multiple embedded-data records")
        axis_embedded = embedded_nodes[0]
        axis_id = axis.get("id")
        if axis_id not in ("x", "y") or axis_id in axis_nodes:
            raise MappingError("unsupported or duplicate embedded axis")
        axis_nodes[axis_id] = axis_embedded
    mappings = review.get("target_axes", {})
    if not isinstance(mappings, dict) or set(mappings) != set(axis_nodes):
        raise MappingError("each embedded X/Y axis requires an explicit reviewed target-axis mapping")
    for axis_id, axis_embedded in axis_nodes.items():
        mapping = mappings[axis_id]
        source_offset = parse_address(axis_embedded.get("mmedaddress"))
        _, _, _, axis_size = _storage_layout(axis_embedded)
        if (
            source_offset is None
            or source_offset < 0
            or not isinstance(mapping, dict)
            or mapping.get("status") != "verified"
            or type(mapping.get("source_offset")) is not int
            or mapping["source_offset"] != source_offset
            or type(mapping.get("target_offset")) is not int
            or mapping["target_offset"] < 0
            or mapping["target_offset"] + axis_size > target_size
            or not _has_evidence(mapping.get("independent_evidence"))
        ):
            raise MappingError(f"axis {axis_id} mapping requires matching source, in-range target and independent evidence")
        axis_embedded.set("mmedaddress", f"0x{mapping['target_offset']:X}")
    recognized_nodes = {id(embedded), *(id(node) for node in axis_nodes.values())}
    if any(id(node) not in recognized_nodes for node in selected_node.iter("EMBEDDEDDATA")):
        raise MappingError("XDF item contains unsupported embedded-data references")
    embedded.set("mmedaddress", f"0x{address:X}")

    for child in list(root):
        if child.tag in ("XDFTABLE", "XDFCONSTANT") and child is not selected_node:
            root.remove(child)
    header = root.find("XDFHEADER")
    if header is not None:
        old_title = _text(header, "deftitle")
        title_node = header.find("deftitle")
        if title_node is not None:
            title_node.text = f"Human-reviewed mapping to OS {review['target_os_id']} (source: {old_title})"
        description_node = header.find("description")
        if description_node is None:
            description_node = ET.SubElement(header, "description")
        old_description = (description_node.text or "").strip()
        note = (
            f"Reviewed mapping to OS {review['target_os_id']} segment "
            f"{review['target_segment_id']} at file offset 0x{address:X}. "
            f"Reviewer: {review['reviewer']}; evidence: "
            + "; ".join(
                str(entry.get("reference", "unspecified"))
                for entry in review["independent_evidence"]
                if isinstance(entry, dict)
            )
            + "."
        )
        description_node.text = (old_description + " " + note).strip()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    fd, temp_name = tempfile.mkstemp(prefix=".e38map-", suffix=".tmp", dir=output_path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(xml_bytes)
            stream.flush()
            os.fsync(stream.fileno())
        if output_path.exists():
            raise MappingError(f"refusing to overwrite existing output: {output_path}")
        os.replace(temp_name, output_path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def export_reviewed_efilive_xdf(
    csv_path: Path,
    target_bin_path: Path,
    entry_ordinal: int,
    review_path: Path,
    output_path: Path,
) -> dict[str, Any]:
    from efilive_csv import parse_efilive_csv

    dataset = parse_efilive_csv(csv_path)
    review = json.loads(review_path.read_text(encoding="utf-8"))
    if not isinstance(review, dict):
        raise MappingError("review manifest must be a JSON object")
    source_sha = dataset["source_sha256"]
    target_bytes = target_bin_path.read_bytes()
    target_sha = sha256_bytes(target_bytes)

    if review.get("status") != "verified":
        raise MappingError("EFILive XDF export requires review status 'verified'")
    if not isinstance(review.get("reviewer"), str) or not review["reviewer"].strip():
        raise MappingError("reviewer is required")
    if not isinstance(review.get("reviewed_at"), str) or not review["reviewed_at"].strip():
        raise MappingError("reviewed_at is required")
    for field in ("target_os_id", "target_segment_id"):
        if not isinstance(review.get(field), str) or not review[field].strip():
            raise MappingError(f"{field} must be supplied by the reviewer")
    if not _has_evidence(review.get("independent_evidence")):
        raise MappingError("at least one independent evidence reference is required")
    if review.get("source_csv_sha256") != source_sha:
        raise MappingError("review manifest does not match the EFILive CSV hash")
    if review.get("target_bin_sha256") != target_sha:
        raise MappingError("review manifest does not match the target BIN hash")
    if type(review.get("entry_ordinal")) is not int or review["entry_ordinal"] != entry_ordinal:
        raise MappingError("review manifest entry ordinal mismatch")
    if not 1 <= entry_ordinal <= len(dataset["entries"]):
        raise MappingError("entry ordinal is outside the EFILive CSV")

    entry = dataset["entries"][entry_ordinal - 1]
    if review.get("calibration_id") != entry["calibration_id"]:
        raise MappingError("review manifest calibration ID mismatch")
    if entry["status"] not in ("parsed_numeric_grid", "parsed_inline_scalar") or entry["value_kind"] != "numeric":
        raise MappingError("only parsed numeric grids and numeric scalars can be exported")
    values = entry["value_tokens"]
    dimensions = entry["dimensions"]
    rows = dimensions["rows"]
    columns = dimensions["columns"]
    if (
        rows <= 0
        or columns <= 0
        or len(values) != rows
        or any(len(row) != columns for row in values)
    ):
        raise MappingError("EFILive values do not match their parsed dimensions")
    data_order = review.get("data_order", "row_major")
    if data_order not in ("row_major", "column_major"):
        raise MappingError("data_order must be 'row_major' or 'column_major'")
    if data_order == "column_major" and (rows <= 1 or columns <= 1):
        raise MappingError("column_major data_order requires a two-dimensional table")

    encoding = review.get("encoding")
    if not isinstance(encoding, dict):
        raise MappingError("an explicit encoding is required")
    bits = encoding.get("element_bits")
    signed = encoding.get("signed")
    byte_order = encoding.get("byte_order")
    if type(bits) is not int or bits not in (8, 16, 32):
        raise MappingError("element_bits must be 8, 16, or 32")
    if type(signed) is not bool:
        raise MappingError("encoding.signed must be an explicit boolean")
    if byte_order != "big":
        raise MappingError("only explicitly reviewed big-endian integer payloads are supported")
    try:
        engineering_per_raw = Fraction(str(encoding.get("engineering_per_raw")))
    except (ValueError, ZeroDivisionError) as exc:
        raise MappingError("engineering_per_raw must be a positive rational such as '1/128'") from exc
    if engineering_per_raw <= 0:
        raise MappingError("engineering_per_raw must be positive")

    tolerance = Fraction(1, 2_000_000)
    raw_values: list[int] = []
    if data_order == "column_major":
        tokens = [values[row][column] for column in range(columns) for row in range(rows)]
    else:
        tokens = [token for row in values for token in row]
    for token in tokens:
        try:
            engineering = Fraction(token)
        except (ValueError, ZeroDivisionError) as exc:
            raise MappingError("EFILive numeric token cannot be represented exactly") from exc
        ideal_raw = engineering / engineering_per_raw
        raw = round(ideal_raw)
        if abs(engineering - raw * engineering_per_raw) > tolerance:
            raise MappingError("encoding does not reproduce an EFILive value within 0.0000005")
        raw_values.append(raw)

    width = bits // 8
    try:
        payload = b"".join(
            value.to_bytes(width, "big", signed=signed) for value in raw_values
        )
    except OverflowError as exc:
        raise MappingError("EFILive cell is outside the selected integer encoding") from exc

    address = review.get("target_file_offset")
    if type(address) is not int or address < 0 or address + len(payload) > len(target_bytes):
        raise MappingError("target_file_offset is invalid or the payload exceeds the BIN")
    if target_bytes[address : address + len(payload)] != payload:
        raise MappingError("target BIN bytes do not exactly match the reviewed EFILive payload")
    if output_path.resolve() in {
        csv_path.resolve(),
        target_bin_path.resolve(),
        review_path.resolve(),
    }:
        raise MappingError("output must not overwrite the CSV, target BIN, or review manifest")
    if output_path.exists():
        raise MappingError(f"refusing to overwrite existing output: {output_path}")

    axis_records = {axis["role"]: axis for axis in entry["axes"]}
    axis_specs: dict[str, tuple[dict[str, Any], int]] = {}
    if rows == 1 and columns == 1:
        if axis_records:
            raise MappingError("scalar entries with axes are not supported")
        item_tag = "XDFCONSTANT"
        xdf_rows, xdf_columns = 1, 1
    elif rows > 1 and columns == 1:
        axis = axis_records.get("row")
        if axis is None or len(axis["value_tokens"]) != rows:
            raise MappingError("one-dimensional table requires a complete row axis")
        axis_specs["x"] = (axis, rows)
        item_tag = "XDFTABLE"
        xdf_rows, xdf_columns = 1, rows
    elif rows == 1 and columns > 1:
        axis = axis_records.get("column")
        if axis is None or len(axis["value_tokens"]) != columns:
            raise MappingError("one-dimensional table requires a complete column axis")
        axis_specs["x"] = (axis, columns)
        item_tag = "XDFTABLE"
        xdf_rows, xdf_columns = 1, columns
    else:
        row_axis = axis_records.get("row")
        column_axis = axis_records.get("column")
        if (
            row_axis is None
            or column_axis is None
            or len(row_axis["value_tokens"]) != rows
            or len(column_axis["value_tokens"]) != columns
        ):
            raise MappingError("two-dimensional table requires complete row and column axes")
        if data_order == "column_major":
            axis_specs["x"] = (row_axis, rows)
            axis_specs["y"] = (column_axis, columns)
            xdf_rows, xdf_columns = columns, rows
        else:
            axis_specs["x"] = (column_axis, columns)
            axis_specs["y"] = (row_axis, rows)
            xdf_rows, xdf_columns = rows, columns
        item_tag = "XDFTABLE"

    axis_reviews = review.get("axes")
    if not isinstance(axis_reviews, dict) or set(axis_reviews) != set(axis_specs):
        raise MappingError("each static X/Y axis requires a separate review and evidence reference")
    for axis_id, (axis, count) in axis_specs.items():
        axis_review = axis_reviews[axis_id]
        if (
            not isinstance(axis_review, dict)
            or axis_review.get("status") != "verified"
            or axis_review.get("source_label") != axis.get("label")
            or type(axis_review.get("value_count")) is not int
            or axis_review["value_count"] != count
            or not _has_evidence(axis_review.get("independent_evidence"))
        ):
            raise MappingError(f"axis {axis_id} review must bind its label, count, and evidence")

    item_uid = "0x" + sha256_bytes(
        f"{source_sha}:{entry_ordinal}:{target_sha}:{address}".encode("utf-8")
    )[:8]
    root = ET.Element("XDFFORMAT", {"version": "1.60"})
    header = ET.SubElement(root, "XDFHEADER")
    ET.SubElement(header, "flags").text = "0x1"
    ET.SubElement(header, "deftitle").text = (
        f"EFILive reviewed export - OS {review['target_os_id']}"
    )
    ET.SubElement(header, "description").text = (
        f"Source CSV SHA-256 {source_sha}; target BIN SHA-256 {target_sha}; "
        f"segment {review['target_segment_id']}; reviewer {review['reviewer']} "
        f"at {review['reviewed_at']}. Static axis labels are copied from the CSV; "
        "axis storage addresses are not mapped."
    )
    ET.SubElement(header, "BASEOFFSET", {"offset": "0", "subtract": "0"})
    ET.SubElement(
        header,
        "DEFAULTS",
        {
            "datasizeinbits": "16",
            "sigdigits": "6",
            "outputtype": "1",
            "signed": "0",
            "lsbfirst": "0",
            "float": "0",
        },
    )
    ET.SubElement(
        header,
        "REGION",
        {
            "type": "0xFFFFFFFF",
            "startaddress": "0x0",
            "size": f"0x{len(target_bytes):X}",
            "regionflags": "0x0",
            "name": "BIN",
            "desc": "Reviewed target image",
        },
    )
    ET.SubElement(header, "CATEGORY", {"index": "0x0", "name": "EFILive reviewed"})

    item = ET.SubElement(root, item_tag, {"uniqueid": item_uid, "flags": "0x0"})
    ET.SubElement(item, "title").text = (
        f"{entry['calibration_id']} - {entry['calibration_name']}"
    )
    evidence_refs = "; ".join(
        record["reference"] for record in review["independent_evidence"]
    )
    ET.SubElement(item, "description").text = (
        f"EFILive entry {entry_ordinal}; exact cell payload matched at file offset "
        f"0x{address:X}; {bits}-bit {'signed' if signed else 'unsigned'} big-endian "
        f"integer; engineering-per-raw {engineering_per_raw}; "
        f"{data_order} stored values. "
        f"Reviewer evidence: {evidence_refs}."
    )
    ET.SubElement(item, "CATEGORYMEM", {"index": "0", "category": "0"})

    for axis_id, (axis, count) in axis_specs.items():
        axis_node = ET.SubElement(item, "XDFAXIS", {"id": axis_id})
        ET.SubElement(axis_node, "indexcount").text = str(count)
        ET.SubElement(axis_node, "units").text = axis.get("units") or ""
        axis_refs = "; ".join(
            record["reference"]
            for record in axis_reviews[axis_id]["independent_evidence"]
        )
        ET.SubElement(axis_node, "description").text = (
            f"{axis.get('label') or axis_id}; reviewed evidence: {axis_refs}"
        )
        for index, token in enumerate(axis["value_tokens"]):
            if axis.get("kind") == "numeric":
                try:
                    Fraction(token)
                except (ValueError, ZeroDivisionError) as exc:
                    raise MappingError(f"axis {axis_id} contains a nonnumeric label") from exc
                ET.SubElement(
                    axis_node, "LABEL", {"index": str(index), "value": token}
                )
            else:
                ET.SubElement(
                    axis_node,
                    "LABEL",
                    {"index": str(index), "value": str(index), "name": token},
                )

    if item_tag == "XDFTABLE":
        z_axis = ET.SubElement(item, "XDFAXIS", {"id": "z"})
        data_parent = z_axis
    else:
        data_parent = item
    embedded = ET.SubElement(
        data_parent,
        "EMBEDDEDDATA",
        {
            "mmedaddress": f"0x{address:X}",
            "mmedelementsizebits": str(bits),
            "mmedrowcount": str(xdf_rows),
            "mmedcolcount": str(xdf_columns),
            "mmedmajorstridebits": "0",
            "mmedminorstridebits": "0",
            "mmedtypeflags": "0x01" if signed else "0x00",
        },
    )
    if engineering_per_raw == 1:
        equation = "X"
    elif engineering_per_raw.numerator == 1:
        equation = f"X/{engineering_per_raw.denominator}"
    else:
        equation = f"X*{engineering_per_raw.numerator}/{engineering_per_raw.denominator}"
    math = ET.SubElement(data_parent, "MATH", {"equation": equation})
    ET.SubElement(math, "VAR", {"id": "X"})

    xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    parsed = parse_xdf_bytes(xml_bytes, str(output_path.resolve()))
    if (
        len(parsed["items"]) != 1
        or parsed["items"][0]["address"] != address
        or parsed["items"][0]["rows"] != xdf_rows
        or parsed["items"][0]["columns"] != xdf_columns
        or parsed["items"][0]["element_bits"] != bits
    ):
        raise MappingError("generated XDF failed structural verification")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=".e38map-efilive-", suffix=".tmp", dir=output_path.parent
    )
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(xml_bytes)
            stream.flush()
            os.fsync(stream.fileno())
        if output_path.exists():
            raise MappingError(f"refusing to overwrite existing output: {output_path}")
        os.replace(temp_name, output_path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)
    return {
        "output_path": str(output_path.resolve()),
        "output_sha256": sha256_bytes(xml_bytes),
        "source_csv_sha256": source_sha,
        "target_bin_sha256": target_sha,
        "calibration_id": entry["calibration_id"],
        "entry_ordinal": entry_ordinal,
        "target_file_offset": address,
        "payload_size_bytes": len(payload),
        "data_order": data_order,
        "static_axis_count": len(axis_specs),
        "note": "The review manifest is a human assertion; exact bytes do not prove semantic identity or runtime use.",
    }


def _load_segment_map(path: Path | None) -> dict[str, Any] | None:
    if path is None:
        return None
    value = json.loads(path.read_text(encoding="utf-8"))
    segments = value.get("segments")
    if not isinstance(segments, dict):
        raise MappingError("segment map JSON must contain a 'segments' object")
    return segments


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as output:
        json.dump(value, output, indent=2, ensure_ascii=False)
        output.write("\n")


def _reject_image_output(out: Path, inputs: Iterable[Path]) -> None:
    for path in inputs:
        if out.resolve() == path.resolve() or (out.exists() and out.samefile(path)):
            raise MappingError("Output must not overwrite an input image")


def repair_e38_master_checksums(
    input_path: Path, output_path: Path, expected_os_id: str
) -> dict[str, Any]:
    from e38_segments import parse_e38_master_segments, repair_e38_master_integrity

    _reject_image_output(output_path, [input_path])
    if output_path.exists():
        raise MappingError(f"refusing to overwrite existing output: {output_path}")

    original = input_path.read_bytes()
    input_hash = sha256_bytes(original)
    before = parse_e38_master_segments(original)
    repaired = repair_e38_master_integrity(original, expected_os_id)
    after = parse_e38_master_segments(repaired)

    allowed_offsets: set[int] = set()
    for segment in before["segments"]:
        allowed_offsets.update(range(segment["start"], segment["start"] + 2))
        allowed_offsets.update(range(segment["start"] + 0x1E, segment["start"] + 0x20))
    if any(
        old != new and offset not in allowed_offsets
        for offset, (old, new) in enumerate(zip(original, repaired))
    ):
        raise MappingError("repair changed bytes outside the six Sum/CVN fields")
    if len(original) != len(repaired):
        raise MappingError("repair changed the input image size")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=".e38map-checksum-", suffix=".tmp", dir=output_path.parent
    )
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(repaired)
            stream.flush()
            os.fsync(stream.fileno())
        if sha256_file(input_path) != input_hash:
            raise MappingError("input image changed while checksum repair was running")
        try:
            os.link(temp_name, output_path)
        except FileExistsError as exc:
            raise MappingError(f"refusing to overwrite existing output: {output_path}") from exc
        except OSError as exc:
            raise MappingError(
                f"could not create output without overwrite semantics: {exc}"
            ) from exc
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)

    output_hash = sha256_file(output_path)
    if output_hash != sha256_bytes(repaired):
        raise MappingError("written output hash does not match repaired bytes")
    return {
        "operation": "offline_e38_master_checksum_repair",
        "input_path": str(input_path.resolve()),
        "output_path": str(output_path.resolve()),
        "input_sha256": input_hash,
        "output_sha256": output_hash,
        "expected_os_id": expected_os_id,
        "all_sums_match": after["all_sums_match"],
        "all_cvns_match": after["all_cvns_match"],
        "segments": [
            {
                "name": old["name"],
                "segment_id": old["segment_id"],
                "sum_before": old["stored_sum"],
                "sum_after": new["stored_sum"],
                "cvn_before": old["stored_cvn"],
                "cvn_after": new["stored_cvn"],
            }
            for old, new in zip(before["segments"], after["segments"])
        ],
        "note": (
            "Recalculates only the six PCM Hammer-compatible master-segment "
            "Sum/CVN fields. This is not independent flashability or recovery validation."
        ),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build offline, evidence-linked calibration mapping candidates."
    )
    parser.add_argument("--version", action="version", version=VERSION)
    commands = parser.add_subparsers(dest="command", required=True)

    catalog = commands.add_parser("catalog", help="index local XDF, BIN, and supported rule XML")
    catalog.add_argument("--root", type=Path, required=True)
    catalog.add_argument("--reference", type=Path, action="append", default=[])
    catalog.add_argument("--out", type=Path, required=True)

    efilive = commands.add_parser(
        "efilive-index", help="index every entry in an EFILive calibration CSV export"
    )
    efilive.add_argument("--csv", type=Path, required=True)
    efilive.add_argument("--out", type=Path, required=True)

    segments = commands.add_parser(
        "e38-segments",
        help="parse E38 master-flash partitions and verify stored sum/CVN fields",
    )
    segments.add_argument("--binary", type=Path, required=True)
    segments.add_argument("--out", type=Path, required=True)

    repair = commands.add_parser(
        "e38-repair-checksums",
        help="write a separate new image with E38 master Sum/CVN fields recalculated",
    )
    repair.add_argument("--binary", type=Path, required=True)
    repair.add_argument("--expected-os-id", required=True)
    repair.add_argument("--out", type=Path, required=True)

    efilive_match = commands.add_parser(
        "efilive-correlate",
        help="search raw binaries for exact supported numeric payload candidates",
    )
    efilive_match.add_argument("--csv", type=Path, required=True)
    efilive_match.add_argument("--binary", type=Path, action="append", required=True)
    efilive_match.add_argument(
        "--id", action="append", help="limit to one or more exact EFILive calibration IDs"
    )
    efilive_match.add_argument("--out", type=Path, required=True)

    paired_match = commands.add_parser(
        "efilive-pair-correlate",
        help="compare same-offset exact-grid candidates across two EFILive/BIN pairs",
    )
    paired_match.add_argument("--ve-csv", type=Path, required=True)
    paired_match.add_argument("--ve-binary", type=Path, required=True)
    paired_match.add_argument("--g8-csv", type=Path, required=True)
    paired_match.add_argument("--g8-binary", type=Path, required=True)
    paired_match.add_argument(
        "--id", action="append", help="limit output to one or more calibration IDs"
    )
    paired_match.add_argument(
        "--include-inline-scalars",
        action="store_true",
        help="run bounded paired exact-value probes for numeric inline scalars",
    )
    paired_match.add_argument(
        "--include-low-information",
        action="store_true",
        help="search low-diversity numeric grids under bounded exact hypotheses",
    )
    paired_match.add_argument("--out", type=Path, required=True)

    efilive_export = commands.add_parser(
        "efilive-export-xdf",
        help="export one explicitly reviewed EFILive mapping after exact BIN-byte verification",
    )
    efilive_export.add_argument("--csv", type=Path, required=True)
    efilive_export.add_argument("--binary", type=Path, required=True)
    efilive_export.add_argument("--entry-ordinal", type=int, required=True)
    efilive_export.add_argument("--review", type=Path, required=True)
    efilive_export.add_argument("--out", type=Path, required=True)

    scan = commands.add_parser("scan", help="scan a binary with UniversalPatcher TableSeek rules")
    scan.add_argument("--binary", type=Path, required=True)
    scan.add_argument("--rules", type=Path, required=True)
    scan.add_argument("--xdf-root", type=Path)
    scan.add_argument("--segment-map", type=Path)
    scan.add_argument("--os-id", help="user-provided label only; not a verified ECU identity")
    scan.add_argument("--out", type=Path, required=True)

    relocate = commands.add_parser(
        "relocate", help="find exact/anchor-based table-location candidates in another BIN"
    )
    relocate.add_argument("--source-xdf", type=Path, required=True)
    relocate.add_argument("--source-bin", type=Path, required=True)
    relocate.add_argument("--target-bin", type=Path, required=True)
    relocate.add_argument("--target-os-id", help="user-provided label only")
    relocate.add_argument("--out", type=Path, required=True)

    export = commands.add_parser(
        "export-xdf", help="export one human-reviewed mapping; never modifies a BIN"
    )
    export.add_argument("--analysis", type=Path, required=True)
    export.add_argument("--source-xdf", type=Path, required=True)
    export.add_argument("--target-bin", type=Path, required=True)
    export.add_argument("--candidate-id", required=True)
    export.add_argument("--review", type=Path, required=True)
    export.add_argument("--out", type=Path, required=True)

    refs = commands.add_parser("ppc-xrefs", help="find bounded straight-line PPC RAM access candidates")
    refs.add_argument("--binary", type=Path, required=True)
    refs.add_argument("--start", type=lambda x: int(x, 0), required=True)
    refs.add_argument("--end", type=lambda x: int(x, 0), required=True)
    refs.add_argument("--address", type=lambda x: int(x, 0), action="append", required=True)
    refs.add_argument("--out", type=Path, required=True)

    code = commands.add_parser("ppc-match", help="compare selected direct PPC table pointer/call sites")
    code.add_argument("--source-bin", type=Path, required=True)
    code.add_argument("--target-bin", type=Path, required=True)
    code.add_argument("--start", type=lambda x: int(x, 0), required=True)
    code.add_argument("--end", type=lambda x: int(x, 0), required=True)
    code.add_argument("--source-table", type=lambda x: int(x, 0), required=True)
    code.add_argument("--target-table", type=lambda x: int(x, 0), action="append", required=True)
    code.add_argument("--out", type=Path, required=True)

    ghidra = commands.add_parser("ghidra-match", help="compare selected Ghidra-exported function candidates")
    ghidra.add_argument("--source-evidence", type=Path, required=True)
    ghidra.add_argument("--target-evidence", type=Path, required=True)
    ghidra.add_argument("--source-bin", type=Path, required=True)
    ghidra.add_argument("--target-bin", type=Path, required=True)
    ghidra.add_argument("--out", type=Path, required=True)

    flow = commands.add_parser("ppc-flow", help="analyze selected exported PPC CFG and dataflow candidates")
    flow.add_argument("--evidence", type=Path, required=True)
    flow.add_argument("--binary", type=Path, required=True)
    flow.add_argument("--seed", type=lambda x: int(x, 0), action="append", required=True)
    flow.add_argument("--allow-image-jump-tables", action="store_true",
                      help="explore validated table candidates under the unverified base-zero/image-bytes assumption")
    flow.add_argument("--allow-unknown-indirect-returns", action="store_true",
                      help="explore unknown indirect-call continuations assuming return and clobbering all tracked state")
    flow.add_argument("--allow-cross-function-direct-jumps", action="store_true",
                      help="explore direct jumps to uniquely owned exported instructions")
    flow.add_argument("--out", type=Path, required=True)
    flow_match = commands.add_parser("ppc-flow-match", help="compare CFG dataflow operation profiles")
    flow_match.add_argument("--source-flow", type=Path, required=True)
    flow_match.add_argument("--target-flow", type=Path, required=True)
    flow_match.add_argument("--out", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "e38-segments":
            from e38_segments import parse_e38_master_segments

            _reject_image_output(args.out, [args.binary])
            if args.out.exists():
                raise MappingError(f"refusing to overwrite existing output: {args.out}")
            result = parse_e38_master_segments(args.binary.read_bytes())
            result["input_path"] = str(args.binary.resolve())
            result["input_sha256"] = sha256_file(args.binary)
            _write_json(args.out, result)
            print(
                f"Parsed {len(result['segments'])} master-flash segments; "
                f"sums={'pass' if result['all_sums_match'] else 'mismatch'}, "
                f"CVNs={'pass' if result['all_cvns_match'] else 'mismatch'}."
            )
        elif args.command == "e38-repair-checksums":
            result = repair_e38_master_checksums(
                args.binary, args.out, args.expected_os_id
            )
            print(json.dumps(result, sort_keys=True))
        elif args.command == "catalog":
            result = build_catalog(args.root, args.reference)
            _write_json(args.out, result)
            print(
                f"Indexed {result['summary']['xdf_files']} XDFs, "
                f"{result['summary']['binary_files']} BINs, "
                f"{result['summary']['table_seek_rules']} TableSeek rules."
            )
            for warning in result["archive_warnings"]:
                print(f"archive warning: {warning}", file=sys.stderr)
        elif args.command == "efilive-index":
            from efilive_csv import parse_efilive_csv

            if args.out.resolve() == args.csv.resolve():
                raise MappingError("output must not overwrite the source EFILive CSV")
            if args.out.exists():
                raise MappingError(f"refusing to overwrite existing output: {args.out}")
            result = parse_efilive_csv(args.csv)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("x", encoding="utf-8") as stream:
                json.dump(result, stream, indent=2, ensure_ascii=False)
                stream.write("\n")
            print(
                json.dumps(
                    {
                        key: value
                        for key, value in result["summary"].items()
                        if key != "duplicate_calibration_ids"
                    },
                    sort_keys=True,
                )
            )
        elif args.command == "efilive-correlate":
            from efilive_csv import correlate_efilive_csv

            if args.out.resolve() == args.csv.resolve() or any(
                args.out.resolve() == path.resolve() for path in args.binary
            ):
                raise MappingError("output must not overwrite an EFILive CSV or target binary")
            if args.out.exists():
                raise MappingError(f"refusing to overwrite existing output: {args.out}")
            result = correlate_efilive_csv(args.csv, args.binary, args.id)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("x", encoding="utf-8") as stream:
                json.dump(result, stream, indent=2, ensure_ascii=False)
                stream.write("\n")
            print(json.dumps(result["summary"], sort_keys=True))
        elif args.command == "efilive-pair-correlate":
            from efilive_csv import pair_efilive_correlations

            input_paths = [
                args.ve_csv,
                args.ve_binary,
                args.g8_csv,
                args.g8_binary,
            ]
            _reject_image_output(args.out, input_paths)
            if args.out.exists():
                raise MappingError(f"refusing to overwrite existing output: {args.out}")
            result = pair_efilive_correlations(
                args.ve_csv,
                args.ve_binary,
                args.g8_csv,
                args.g8_binary,
                args.id,
                include_inline_scalars=args.include_inline_scalars,
                include_low_information=args.include_low_information,
            )
            _write_json(args.out, result)
            print(json.dumps(result["summary"], sort_keys=True))
        elif args.command == "efilive-export-xdf":
            result = export_reviewed_efilive_xdf(
                args.csv,
                args.binary,
                args.entry_ordinal,
                args.review,
                args.out,
            )
            print(json.dumps(result, sort_keys=True))
        elif args.command == "scan":
            result = scan_table_seek(
                args.binary,
                args.rules,
                os_id=args.os_id,
                segment_map=_load_segment_map(args.segment_map),
                xdf_root=args.xdf_root,
            )
            _write_json(args.out, result)
            print(json.dumps(result["summary"], sort_keys=True))
        elif args.command == "relocate":
            result = locate_relocations(
                args.source_xdf,
                args.source_bin,
                args.target_bin,
                target_os_id=args.target_os_id,
            )
            _write_json(args.out, result)
            print(json.dumps(result["summary"], sort_keys=True))
        elif args.command == "ppc-xrefs":
            from ppc_evidence import xrefs
            _reject_image_output(args.out, [args.binary])
            result = xrefs(args.binary.read_bytes(), args.start, args.end, args.address)
            result["input_path"] = str(args.binary.resolve())
            _write_json(args.out, result)
            print(f"Found {len(result['accesses'])} direct-address candidates; indirect accesses are incomplete.")
        elif args.command == "ppc-match":
            from ppc_evidence import match_sites
            _reject_image_output(args.out, [args.source_bin, args.target_bin])
            result = match_sites(args.source_bin.read_bytes(), args.target_bin.read_bytes(),
                                 args.start, args.end, args.source_table, args.target_table)
            result["source_path"] = str(args.source_bin.resolve())
            result["target_path"] = str(args.target_bin.resolve())
            _write_json(args.out, result)
            print(f"Found {len(result['matches'])} code-site candidate pairs; none are verified.")
        elif args.command == "ghidra-match":
            from ghidra_evidence import compare
            files = [args.source_bin, args.target_bin]
            files += [root / name for root in (args.source_evidence, args.target_evidence)
                      for name in ("functions.csv", "instructions.csv", "references.csv")]
            _reject_image_output(args.out, files)
            result = compare(args.source_evidence, args.target_evidence,
                             args.source_bin, args.target_bin)
            _write_json(args.out, result)
            print(f"Compared {len(result['matches'])} function pairs; none are verified.")
        elif args.command == "ppc-flow":
            from ppc_cfg_flow import analyze_export
            _reject_image_output(args.out, [args.binary, args.evidence / "functions.csv",
                                           args.evidence / "instructions.csv",
                                           args.evidence / "cfg-edges.csv"])
            result = analyze_export(args.evidence, args.binary, args.seed,
                                    allow_image_jump_tables=args.allow_image_jump_tables,
                                    allow_unknown_indirect_returns=args.allow_unknown_indirect_returns,
                                    allow_cross_function_direct_jumps=args.allow_cross_function_direct_jumps)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("x", encoding="utf-8") as stream:
                json.dump(result, stream, indent=2)
                stream.write("\n")
            print(f"Found {len(result['memory_accesses'])} CFG dataflow candidates; none are verified.")
        elif args.command == "ppc-flow-match":
            from ppc_cfg_flow import compare_flows
            _reject_image_output(args.out, [args.source_flow, args.target_flow])
            with args.source_flow.open(encoding="utf-8") as stream:
                source_flow = json.load(stream)
            with args.target_flow.open(encoding="utf-8") as stream:
                target_flow = json.load(stream)
            result = compare_flows(source_flow, target_flow)
            result["source_flow_sha256"] = hashlib.sha256(args.source_flow.read_bytes()).hexdigest()
            result["target_flow_sha256"] = hashlib.sha256(args.target_flow.read_bytes()).hexdigest()
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("x", encoding="utf-8") as stream:
                json.dump(result, stream, indent=2)
                stream.write("\n")
            print(f"Compared {len(result['matches'])} CFG dataflow pairs; none are verified.")
        else:
            export_reviewed_xdf(
                args.analysis,
                args.source_xdf,
                args.target_bin,
                args.candidate_id,
                args.review,
                args.out,
            )
            print(f"Exported reviewed XDF metadata to {args.out}; no BIN was modified.")
    except (MappingError, ValueError, OSError, csv.Error, json.JSONDecodeError, ET.ParseError) as exc:
        print(f"e38map: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
