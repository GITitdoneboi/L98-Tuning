# SPDX-License-Identifier: GPL-3.0-only
"""Lossless structural parser for EFILive calibration CSV exports."""

from __future__ import annotations

import csv
import hashlib
import io
import re
import struct
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


_CALIBRATION_ID = re.compile(r"^[A-Z]\d{4}$")
_UNIT_SUFFIX = re.compile(r"^(.*?)(?:\s+\(([^()]*)\)|\s+(°[CF]|Grams/Cylinder))$")


class EfiliveCsvError(ValueError):
    """Raised when an EFILive export cannot be parsed without guessing."""


def _decode_csv(data: bytes) -> tuple[str, str]:
    try:
        return data.decode("utf-8-sig"), "utf-8-sig"
    except UnicodeDecodeError:
        try:
            return data.decode("cp1252"), "cp1252"
        except UnicodeDecodeError:
            return data.decode("latin-1"), "latin-1"


def _is_calibration_header(row: list[str]) -> bool:
    return (
        len(row) >= 2
        and _CALIBRATION_ID.fullmatch(row[0].strip()) is not None
        and bool(row[1].strip())
    )


def _decimal(token: str) -> Decimal | None:
    try:
        value = Decimal(token.strip())
    except (InvalidOperation, ValueError):
        return None
    return value if value.is_finite() else None


def _numeric_row(
    row: list[str], preceding_row: list[str] | None = None
) -> tuple[list[str], list[str], list[Decimal]] | None:
    fields = list(row)
    while fields and not fields[-1].strip():
        fields.pop()
    if not fields:
        return None
    if not fields[0].strip():
        start = 1
    elif _decimal(fields[0]) is None:
        if (
            preceding_row is None
            or len(preceding_row) != len(fields)
            or not preceding_row[0].strip()
            or _decimal(preceding_row[0]) is not None
        ):
            return None
        start = 1
    else:
        start = 0
    tokens = fields[start:]
    if not tokens or any(not field.strip() for field in tokens):
        return None
    values = [_decimal(field) for field in tokens]
    if any(value is None for value in values):
        return None
    return fields, tokens, [value for value in values if value is not None]


def _label(label: str) -> dict[str, str | None]:
    raw = label.strip()
    match = _UNIT_SUFFIX.fullmatch(raw)
    if match:
        return {
            "label": raw,
            "name": match.group(1).strip() or None,
            "units": (match.group(2) or match.group(3)).strip(),
        }
    return {"label": raw or None, "name": raw or None, "units": None}


def _numeric_runs(
    rows: list[list[str]],
) -> list[list[tuple[int, list[str], list[str], list[Decimal]]]]:
    runs: list[list[tuple[int, list[str], list[str], list[Decimal]]]] = []
    current: list[tuple[int, list[str], list[str], list[Decimal]]] = []
    width: int | None = None
    for row_index, row in enumerate(rows):
        parsed = _numeric_row(row, rows[row_index - 1] if row_index > 0 else None)
        if parsed is None:
            if current:
                runs.append(current)
                current = []
            width = None
            continue
        fields, tokens, values = parsed
        if current and len(fields) != width:
            runs.append(current)
            current = []
        width = len(fields)
        current.append((row_index, fields, tokens, values))
    if current:
        runs.append(current)
    return runs


def _nearest_header(rows: list[list[str]], row_index: int) -> list[str] | None:
    for index in range(row_index - 1, max(-1, row_index - 5), -1):
        row = rows[index]
        if any(cell.strip() for cell in row):
            return row
    return None


def _secondary_axis_label(rows: list[list[str]], row_index: int) -> str | None:
    for index in range(row_index - 1, max(-1, row_index - 5), -1):
        row = rows[index]
        if len(row) >= 2 and not row[0].strip() and row[1].strip():
            return row[1].strip()
    return None


def _categorical_grid(rows: list[list[str]]) -> tuple[list[str], list[list[str]]] | None:
    candidates: list[tuple[list[str], list[list[str]]]] = []
    for start, row in enumerate(rows):
        header = list(row)
        while header and not header[-1].strip():
            header.pop()
        if len(header) < 2 or not all(cell.strip() for cell in header):
            continue
        words = {cell.strip().lower() for cell in header}
        if header[0].strip() != "." and not words.intersection(
            {"value", "state", "type", "enable", "disable", "name"}
        ):
            continue
        data_rows: list[list[str]] = []
        for following in rows[start + 1 :]:
            cells = list(following)
            while cells and not cells[-1].strip():
                cells.pop()
            if len(cells) != len(header) or not all(cell.strip() for cell in cells):
                break
            data_rows.append(cells)
        if data_rows:
            candidates.append((header, data_rows))
    return max(candidates, key=lambda item: len(item[1])) if candidates else None


def _entry_record(
    ordinal: int,
    header_line: int,
    header: list[str],
    rows: list[list[str]],
) -> dict[str, Any]:
    runs = _numeric_runs(rows)
    primary = max(runs, key=lambda run: (len(run), len(run[0][1]))) if runs else []
    numeric_grid: list[list[str]] = []
    categorical_grid: list[list[str]] = []
    row_axis_values: list[str] = []
    axes: list[dict[str, Any]] = []
    cell_unit: dict[str, str | None] | None = None
    value_source = "rows"
    value_kind = "numeric"

    if primary:
        first_row_index = primary[0][0]
        prior_header = _nearest_header(rows, first_row_index)
        width = len(primary[0][1])
        has_row_axis = (
            prior_header is not None
            and len(prior_header) == width
            and _decimal(prior_header[0]) is None
            and bool(prior_header[0].strip())
        )
        if has_row_axis:
            row_axis_values = [fields[0] for _, fields, _, _ in primary]
            numeric_grid = [fields[1:] for _, fields, _, _ in primary]
            axes.append(
                {
                    "role": "row",
                    **_label(prior_header[0]),
                    "kind": (
                        "numeric"
                        if all(_decimal(token) is not None for token in row_axis_values)
                        else "categorical"
                    ),
                    "value_tokens": row_axis_values,
                }
            )
        else:
            numeric_grid = [tokens for _, _, tokens, _ in primary]

        cell_columns = len(numeric_grid[0]) if numeric_grid else 0
        if cell_columns == 1 and prior_header and len(prior_header) >= 2:
            cell_unit = _label(prior_header[-1])

        if cell_columns > 1 and prior_header and len(prior_header) == width:
            column_tokens = prior_header[1:]
            parent_label = _secondary_axis_label(rows, first_row_index)
            parsed_columns = [_decimal(token) for token in column_tokens]
            axes.append(
                {
                    "role": "column",
                    **_label(parent_label if parent_label and parent_label != "." else "Columns"),
                    "kind": (
                        "numeric"
                        if all(value is not None for value in parsed_columns)
                        else "categorical"
                    ),
                    "value_tokens": column_tokens,
                }
            )

    if not numeric_grid:
        category = _categorical_grid(rows)
        if category:
            category_header, category_rows = category
            categorical_grid = [row[1:] for row in category_rows]
            row_axis_values = [row[0] for row in category_rows]
            axes.append(
                {
                    "role": "row",
                    **_label(category_header[0]),
                    "kind": "categorical",
                    "value_tokens": row_axis_values,
                }
            )
            if len(category_header) > 2:
                axes.append(
                    {
                        "role": "column",
                        **_label("Columns"),
                        "kind": "categorical",
                        "value_tokens": category_header[1:],
                    }
                )
            value_source = "categorical_rows"
            value_kind = "text"

    has_nonempty_data_rows = any(any(cell.strip() for cell in row) for row in rows)
    if not numeric_grid and not categorical_grid and not has_nonempty_data_rows:
        numeric_grid = [[header[1]]]
        value_source = "inline_name"
        value_kind = "numeric" if _decimal(header[1]) is not None else "text"

    entry_status = (
        "parsed_numeric_grid"
        if numeric_grid and value_source == "rows"
        else "parsed_categorical_grid"
        if categorical_grid
        else "parsed_inline_scalar"
        if numeric_grid
        else "raw_only"
    )
    value_grid = numeric_grid or categorical_grid
    numeric_row_count = len(value_grid)
    numeric_column_count = len(value_grid[0]) if value_grid else 0
    return {
        "ordinal": ordinal,
        "source_line": header_line,
        "calibration_id": header[0].strip(),
        "calibration_name": header[1],
        "status": entry_status,
        "value_source": value_source if value_grid else None,
        "value_kind": value_kind if value_grid else None,
        "dimensions": {
            "rows": numeric_row_count,
            "columns": numeric_column_count,
            "orientation": "row-major source order",
        },
        "axes": axes,
        "cell_units": cell_unit,
        "value_tokens": value_grid,
        "raw_rows": rows,
        "numeric_runs": [
            {
                "row_count": len(run),
                "column_count": len(run[0][1]),
            "source_row_indexes": [row_index for row_index, _, _, _ in run],
            }
            for run in runs
        ],
    }


def parse_efilive_csv_bytes(data: bytes, source_path: str) -> dict[str, Any]:
    text, encoding = _decode_csv(data)
    try:
        reader = csv.reader(io.StringIO(text, newline=""))
        records: list[tuple[int, list[str]]] = []
        previous_line = 0
        for row in reader:
            records.append((previous_line + 1, row))
            previous_line = reader.line_num
    except csv.Error as exc:
        raise EfiliveCsvError(f"Malformed EFILive CSV {source_path}: {exc}") from exc

    starts = [
        index for index, (_, row) in enumerate(records) if _is_calibration_header(row)
    ]
    if not starts:
        raise EfiliveCsvError(f"No EFILive calibration entries found in {source_path}")

    metadata_rows = [row for _, row in records[: starts[0]]]
    entries: list[dict[str, Any]] = []
    for ordinal, start in enumerate(starts, 1):
        end = starts[ordinal] if ordinal < len(starts) else len(records)
        line, header = records[start]
        raw_rows = [row for _, row in records[start + 1 : end]]
        entries.append(_entry_record(ordinal, line, header, raw_rows))

    occurrences: dict[str, list[int]] = {}
    for entry in entries:
        occurrences.setdefault(entry["calibration_id"], []).append(entry["ordinal"])
    duplicate_ids = {
        calibration_id: ordinals
        for calibration_id, ordinals in occurrences.items()
        if len(ordinals) > 1
    }
    metadata = {
        "raw_rows": metadata_rows,
        "declared_file_name": next(
            (row[1] for row in metadata_rows if len(row) >= 2 and row[0] == "File"),
            None,
        ),
        "exported": next(
            (row[1:] for row in metadata_rows if row and row[0] == "Exported"),
            None,
        ),
    }
    return {
        "schema_version": 1,
        "format": "EFILive calibration CSV",
        "source_path": source_path,
        "source_sha256": hashlib.sha256(data).hexdigest(),
        "source_size_bytes": len(data),
        "source_encoding": encoding,
        "metadata": metadata,
        "summary": {
            "entries": len(entries),
            "unique_calibration_ids": len(occurrences),
            "duplicate_entry_count": len(entries) - len(occurrences),
            "duplicate_calibration_ids": duplicate_ids,
            "entries_with_numeric_grid": sum(
                entry["status"] == "parsed_numeric_grid" for entry in entries
            ),
            "entries_with_inline_scalar": sum(
                entry["status"] == "parsed_inline_scalar" for entry in entries
            ),
            "entries_with_categorical_grid": sum(
                entry["status"] == "parsed_categorical_grid" for entry in entries
            ),
            "entries_raw_only": sum(entry["status"] == "raw_only" for entry in entries),
        },
        "entries": entries,
    }


def parse_efilive_csv(path: Path) -> dict[str, Any]:
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise EfiliveCsvError(f"Cannot read EFILive CSV {path}: {exc}") from exc
    return parse_efilive_csv_bytes(data, str(path.resolve()))


def correlate_efilive_csv(
    csv_path: Path,
    binary_paths: list[Path],
    calibration_ids: list[str] | None = None,
    *,
    max_hits_per_payload: int = 16,
    include_low_information: bool = False,
) -> dict[str, Any]:
    from e38_segments import (
        E38SegmentError,
        master_segment_for_offset,
        parse_e38_master_segments,
    )

    dataset = parse_efilive_csv(csv_path)
    binary_records: list[dict[str, Any]] = []
    for path in binary_paths:
        try:
            data = path.read_bytes()
        except OSError as exc:
            raise EfiliveCsvError(f"Cannot read target binary {path}: {exc}") from exc
        try:
            segment_parse = parse_e38_master_segments(data)
        except E38SegmentError as exc:
            segment_parse = {
                "segments": [],
                "status": "not_parsed",
                "reason": str(exc),
            }
        else:
            segment_parse["status"] = "parsed"
        binary_records.append(
            {
                "path": str(path.resolve()),
                "sha256": hashlib.sha256(data).hexdigest(),
                "size_bytes": len(data),
                "master_flash_segment_parse": segment_parse,
                "data": data,
            }
        )

    requested_ids = set(calibration_ids or ())
    results: list[dict[str, Any]] = []
    skipped: dict[str, int] = {}
    searched = 0
    for entry in dataset["entries"]:
        if requested_ids and entry["calibration_id"] not in requested_ids:
            continue
        if entry["status"] != "parsed_numeric_grid":
            skipped[entry["status"]] = skipped.get(entry["status"], 0) + 1
            continue

        rows = entry["value_tokens"]
        try:
            matrix = [[Decimal(token) for token in row] for row in rows]
        except (InvalidOperation, TypeError):
            skipped["non_numeric_grid"] = skipped.get("non_numeric_grid", 0) + 1
            continue
        if not matrix or not matrix[0] or any(len(row) != len(matrix[0]) for row in matrix):
            skipped["non_rectangular_grid"] = skipped.get("non_rectangular_grid", 0) + 1
            continue
        cell_count = sum(len(row) for row in matrix)
        distinct_count = len({value for row in matrix for value in row})
        if (cell_count < 8 or distinct_count < 3) and not include_low_information:
            skipped["low_information_numeric_grid"] = (
                skipped.get("low_information_numeric_grid", 0) + 1
            )
            continue

        sequences: list[tuple[str, list[Decimal]]] = [
            ("row_major", [value for row in matrix for value in row])
        ]
        if len(matrix) > 1 and len(matrix[0]) > 1:
            sequences.append(
                (
                    "column_major",
                    [matrix[row][column] for column in range(len(matrix[0])) for row in range(len(matrix))],
                )
            )
            unique_columns: set[tuple[Decimal, ...]] = set()
            for column in range(len(matrix[0])):
                values = tuple(row[column] for row in matrix)
                if values not in unique_columns and len(values) >= 8 and len(set(values)) >= 3:
                    unique_columns.add(values)
                    sequences.append((f"column_{column}", list(values)))

        candidates: dict[tuple[str, str, int, str], dict[str, Any]] = {}
        for sequence_name, values in sequences:
            payloads: dict[bytes, list[dict[str, Any]]] = {}
            for width in (1, 2, 4):
                for divisor in (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384, 32768):
                    integers: list[int] = []
                    representable = True
                    for value in values:
                        scaled = value * divisor
                        integer = int(scaled.to_integral_value())
                        if abs(scaled - integer) > Decimal("0.0000005") * divisor:
                            representable = False
                            break
                        integers.append(integer)
                    if not representable:
                        continue
                    for signed in (False, True):
                        if not signed and any(value < 0 for value in integers):
                            continue
                        for byte_order in (("big", "little") if width > 1 else ("big",)):
                            try:
                                payload = b"".join(
                                    value.to_bytes(width, byte_order, signed=signed)
                                    for value in integers
                                )
                            except OverflowError:
                                continue
                            payloads.setdefault(payload, []).append(
                                {
                                    "type": ("S" if signed else "U") + f"INT{width * 8}",
                                    "byte_order": byte_order,
                                    "engineering_per_raw": f"1/{divisor}",
                                    "rounding_tolerance_engineering": "0.0000005",
                                }
                            )

            for byte_order, prefix in (("big", ">"), ("little", "<")):
                try:
                    payload = b"".join(
                        struct.pack(prefix + "f", float(value)) for value in values
                    )
                except (OverflowError, struct.error):
                    continue
                payloads.setdefault(payload, []).append(
                    {
                        "type": "FLOAT32",
                        "byte_order": byte_order,
                        "engineering_per_raw": "identity",
                        "rounding_tolerance_engineering": "0.0000005",
                    }
                )

            for payload, encodings in payloads.items():
                payload_sha = hashlib.sha256(payload).hexdigest()
                for binary in binary_records:
                    data = binary["data"]
                    offsets: list[int] = []
                    cursor = 0
                    while len(offsets) <= max_hits_per_payload:
                        found = data.find(payload, cursor)
                        if found < 0:
                            break
                        offsets.append(found)
                        cursor = found + 1
                    truncated = len(offsets) > max_hits_per_payload
                    for offset in offsets[:max_hits_per_payload]:
                        key = (
                            binary["path"],
                            sequence_name,
                            offset,
                            payload_sha,
                        )
                        candidate = candidates.setdefault(
                            key,
                            {
                                "status": "exact_bytes_candidate",
                                "target_binary_sha256": binary["sha256"],
                                "target_binary_path": binary["path"],
                                "target_binary_size_bytes": binary["size_bytes"],
                                "target_file_offset": offset,
                                "data_bytes": len(payload),
                                "payload_sha256": payload_sha,
                                "sequence": sequence_name,
                                "encoding_hypotheses": [],
                                "search_hits_truncated": truncated,
                            },
                        )
                        if "target_master_flash_segment" not in candidate:
                            segment = master_segment_for_offset(
                                binary["master_flash_segment_parse"]["segments"],
                                offset,
                            )
                            candidate["target_master_flash_segment"] = (
                                {
                                    "name": segment["name"],
                                    "segment_id": segment["segment_id"],
                                    "start": segment["start"],
                                    "end_inclusive": segment["end_inclusive"],
                                    "sum_matches": segment["sum_matches"],
                                    "cvn_matches": segment["cvn_matches"],
                                }
                                if segment is not None
                                else None
                            )
                        for encoding in encodings:
                            if encoding not in candidate["encoding_hypotheses"]:
                                candidate["encoding_hypotheses"].append(encoding)
                        candidate["search_hits_truncated"] |= truncated

        searched += 1
        results.append(
            {
                "entry_ordinal": entry["ordinal"],
                "calibration_id": entry["calibration_id"],
                "calibration_name": entry["calibration_name"],
                "dimensions": entry["dimensions"],
                "axes": entry["axes"],
                "cell_units": entry["cell_units"],
                "cell_count": cell_count,
                "distinct_value_count": distinct_count,
                "status": "candidate_matches_found" if candidates else "no_exact_supported_encoding_match",
                "interpretation": (
                    "Exact numeric bytes are candidate evidence only; EFILive segment "
                    "identity, encoding semantics, axes and runtime use remain unverified. "
                    "Any target master-flash label is parsed from the E38 image header."
                ),
                "candidates": sorted(
                    candidates.values(),
                    key=lambda candidate: (
                        candidate["target_binary_sha256"],
                        candidate["target_file_offset"],
                        candidate["sequence"],
                    ),
                ),
            }
        )

    if requested_ids:
        missing_ids = sorted(requested_ids - {
            entry["calibration_id"] for entry in dataset["entries"]
        })
    else:
        missing_ids = []
    return {
        "schema_version": 1,
        "operation": "efilive_numeric_payload_candidates",
        "source_csv": {
            "path": dataset["source_path"],
            "sha256": dataset["source_sha256"],
            "size_bytes": dataset["source_size_bytes"],
            "declared_file_name": dataset["metadata"]["declared_file_name"],
        },
        "search_method": {
            "exact_byte_search": True,
            "numeric_grid_entries_only": True,
            "include_low_information_numeric_grids": include_low_information,
            "integer_widths_bytes": [1, 2, 4],
            "integer_byte_orders": ["big", "little"],
            "float_types": ["FLOAT32"],
            "float_byte_orders": ["big", "little"],
            "engineering_value_formula": "engineering value = stored integer / power-of-two divisor",
            "power_of_two_divisors": [
                1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384, 32768
            ],
            "axes_searched": False,
            "float_encodings_searched": True,
            "affine_offsets_searched": False,
            "offset_alignment_enforced": False,
            "segment_scope": "whole input file; no automatic/manual segment equivalence assumed",
            "master_flash_segment_labels": (
                "Parsed from the E38 master-flash table where available; distinct from "
                "EFILive calibration-section metadata."
            ),
            "no_match_means": "no match under the supported exact encodings, not absence from the image",
        },
        "target_binaries": [
            {key: value for key, value in binary.items() if key != "data"}
            for binary in binary_records
        ],
        "requested_calibration_ids": sorted(requested_ids) if requested_ids else None,
        "missing_calibration_ids": missing_ids,
        "summary": {
            "dataset_entries": dataset["summary"]["entries"],
            "dataset_unique_calibration_ids": dataset["summary"]["unique_calibration_ids"],
            "entries_searched": searched,
            "entries_skipped": sum(skipped.values()),
            "skipped_reasons": skipped,
            "entries_with_candidate_matches": sum(
                result["status"] == "candidate_matches_found" for result in results
            ),
            "entries_without_supported_exact_match": sum(
                result["status"] == "no_exact_supported_encoding_match" for result in results
            ),
            "candidate_count": sum(len(result["candidates"]) for result in results),
        },
        "results": results,
    }


def _entry_cell_count(entry: dict[str, Any]) -> int:
    dimensions = entry.get("dimensions") or {}
    rows = dimensions.get("rows", 0)
    columns = dimensions.get("columns", 0)
    return rows * columns if isinstance(rows, int) and isinstance(columns, int) else 0


def _paired_candidate_index(
    result: dict[str, Any] | None,
) -> dict[tuple[int, str, int, str], tuple[dict[str, Any], dict[str, Any]]]:
    indexed: dict[
        tuple[int, str, int, str], tuple[dict[str, Any], dict[str, Any]]
    ] = {}
    if result is None:
        return indexed
    for candidate in result.get("candidates", []):
        if candidate.get("sequence") not in {"row_major", "column_major"}:
            continue
        for encoding in candidate.get("encoding_hypotheses", []):
            key = (
                candidate["target_file_offset"],
                candidate["sequence"],
                candidate["data_bytes"],
                "\0".join(
                    (
                        encoding.get("type", ""),
                        encoding.get("byte_order", ""),
                        encoding.get("engineering_per_raw", ""),
                    )
                ),
            )
            indexed[key] = (candidate, encoding)
    return indexed


def _entry_scan_status(
    entry: dict[str, Any], scan_result: dict[str, Any] | None
) -> str:
    if scan_result is not None:
        return scan_result["status"]
    if entry["status"] != "parsed_numeric_grid":
        return f"not_searched_{entry['status']}"
    values = [
        Decimal(token)
        for row in entry.get("value_tokens", [])
        for token in row
    ]
    if _entry_cell_count(entry) < 8 or len(set(values)) < 3:
        return "not_searched_low_information_numeric_grid"
    return "not_searched_by_supported_grid_hypotheses"


def _inline_numeric_scalar(entry: dict[str, Any] | None) -> Decimal | None:
    if (
        entry is None
        or entry.get("status") != "parsed_inline_scalar"
        or entry.get("value_kind") != "numeric"
    ):
        return None
    tokens = entry.get("value_tokens") or []
    if len(tokens) != 1 or len(tokens[0]) != 1:
        return None
    return _decimal(tokens[0][0])


def _scalar_encoding_payloads(value: Decimal) -> dict[str, bytes]:
    payloads: dict[str, bytes] = {}
    divisors = (
        1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096,
        8192, 16384, 32768, 10, 100, 1000, 10000,
    )
    for width in (1, 2, 4, 8):
        for divisor in divisors:
            scaled = value * divisor
            integer = int(scaled.to_integral_value())
            if abs(scaled - integer) > Decimal("0.0000005") * divisor:
                continue
            for signed in (False, True):
                if not signed and integer < 0:
                    continue
                orders = ("big", "little") if width > 1 else ("big",)
                for byte_order in orders:
                    try:
                        payload = integer.to_bytes(width, byte_order, signed=signed)
                    except OverflowError:
                        continue
                    signature = "\0".join(
                        (
                            ("S" if signed else "U") + f"INT{width * 8}",
                            byte_order,
                            f"1/{divisor}",
                        )
                    )
                    payloads[signature] = payload

    for width, fmt in ((4, "f"), (8, "d")):
        for byte_order, prefix in (("big", ">"), ("little", "<")):
            try:
                payload = struct.pack(prefix + fmt, float(value))
            except (OverflowError, struct.error):
                continue
            signature = "\0".join(
                (f"FLOAT{width * 8}", byte_order, "identity")
            )
            payloads[signature] = payload
    return payloads


def _find_exact_offsets(
    data: bytes, payload: bytes, max_hits: int = 256
) -> tuple[list[int], bool]:
    offsets: list[int] = []
    cursor = 0
    while len(offsets) <= max_hits:
        found = data.find(payload, cursor)
        if found < 0:
            break
        offsets.append(found)
        cursor = found + 1
    return offsets[:max_hits], len(offsets) > max_hits


def pair_efilive_correlations(
    ve_csv: Path,
    ve_binary: Path,
    g8_csv: Path,
    g8_binary: Path,
    calibration_ids: list[str] | None = None,
    *,
    include_inline_scalars: bool = False,
    include_low_information: bool = False,
) -> dict[str, Any]:
    """Compare table candidates and optional numeric scalars across two reported pairs."""
    from e38_segments import master_segment_for_offset

    ve_dataset = parse_efilive_csv(ve_csv)
    g8_dataset = parse_efilive_csv(g8_csv)
    ve_hits = correlate_efilive_csv(
        ve_csv,
        [ve_binary],
        calibration_ids,
        include_low_information=include_low_information,
    )
    g8_hits = correlate_efilive_csv(
        g8_csv,
        [g8_binary],
        calibration_ids,
        include_low_information=include_low_information,
    )
    ve_results = {item["entry_ordinal"]: item for item in ve_hits["results"]}
    g8_results = {item["entry_ordinal"]: item for item in g8_hits["results"]}
    ve_binary_data = b""
    g8_binary_data = b""
    if include_inline_scalars:
        try:
            ve_binary_data = ve_binary.read_bytes()
            g8_binary_data = g8_binary.read_bytes()
        except OSError as exc:
            raise EfiliveCsvError(f"Cannot reread paired target binary: {exc}") from exc
        if (
            hashlib.sha256(ve_binary_data).hexdigest()
            != ve_hits["target_binaries"][0]["sha256"]
        ):
            raise EfiliveCsvError(f"Paired target changed during scan: {ve_binary}")
        if (
            hashlib.sha256(g8_binary_data).hexdigest()
            != g8_hits["target_binaries"][0]["sha256"]
        ):
            raise EfiliveCsvError(f"Paired target changed during scan: {g8_binary}")

    requested = set(calibration_ids or ())
    calibration_ids_to_compare = sorted(
        requested
        or (
            {entry["calibration_id"] for entry in ve_dataset["entries"]}
            | {entry["calibration_id"] for entry in g8_dataset["entries"]}
        )
    )
    ve_by_id: dict[str, list[dict[str, Any]]] = {}
    g8_by_id: dict[str, list[dict[str, Any]]] = {}
    for entry in ve_dataset["entries"]:
        ve_by_id.setdefault(entry["calibration_id"], []).append(entry)
    for entry in g8_dataset["entries"]:
        g8_by_id.setdefault(entry["calibration_id"], []).append(entry)

    pairs: list[dict[str, Any]] = []
    for calibration_id in calibration_ids_to_compare:
        ve_entries = ve_by_id.get(calibration_id, [])
        g8_entries = g8_by_id.get(calibration_id, [])
        occurrence_count = max(len(ve_entries), len(g8_entries))
        for occurrence_index in range(occurrence_count):
            ve_entry = ve_entries[occurrence_index] if occurrence_index < len(ve_entries) else None
            g8_entry = g8_entries[occurrence_index] if occurrence_index < len(g8_entries) else None
            ve_result = (
                ve_results.get(ve_entry["ordinal"]) if ve_entry is not None else None
            )
            g8_result = (
                g8_results.get(g8_entry["ordinal"]) if g8_entry is not None else None
            )
            grid_search_truncated = any(
                candidate.get("search_hits_truncated", False)
                for result in (ve_result, g8_result)
                if result is not None
                for candidate in result.get("candidates", [])
            )
            if ve_entry is None or g8_entry is None:
                status = "missing_in_ve_export" if ve_entry is None else "missing_in_g8_export"
                common_candidates: list[dict[str, Any]] = []
                same_shape = False
                differing_cells = None
            else:
                same_shape = ve_entry.get("dimensions") == g8_entry.get("dimensions")
                ve_values = ve_entry.get("value_tokens") or []
                g8_values = g8_entry.get("value_tokens") or []
                if same_shape and ve_entry["status"] == g8_entry["status"] == "parsed_numeric_grid":
                    ve_flat = [Decimal(token) for row in ve_values for token in row]
                    g8_flat = [Decimal(token) for row in g8_values for token in row]
                    differing_cells = (
                        sum(left != right for left, right in zip(ve_flat, g8_flat))
                        if len(ve_flat) == len(g8_flat)
                        else None
                    )
                else:
                    differing_cells = None

                can_pair_full_grids = (
                    same_shape
                    and ve_entry["status"] == "parsed_numeric_grid"
                    and g8_entry["status"] == "parsed_numeric_grid"
                )
                ve_index = (
                    _paired_candidate_index(ve_result)
                    if can_pair_full_grids
                    else {}
                )
                g8_index = (
                    _paired_candidate_index(g8_result)
                    if can_pair_full_grids
                    else {}
                )
                common_candidates = []
                for key in sorted(ve_index.keys() & g8_index.keys()):
                    ve_candidate, ve_encoding = ve_index[key]
                    g8_candidate, g8_encoding = g8_index[key]
                    common_candidates.append(
                        {
                            "status": "paired_exact_full_grid_candidate",
                            "target_file_offset": key[0],
                            "target_file_offset_hex": f"0x{key[0]:X}",
                            "sequence": key[1],
                            "data_bytes": key[2],
                            "encoding": {
                                "type": ve_encoding["type"],
                                "byte_order": ve_encoding["byte_order"],
                                "engineering_per_raw": ve_encoding["engineering_per_raw"],
                            },
                            "ve_payload_sha256": ve_candidate["payload_sha256"],
                            "g8_payload_sha256": g8_candidate["payload_sha256"],
                            "ve_master_flash_segment": ve_candidate.get(
                                "target_master_flash_segment"
                            ),
                            "g8_master_flash_segment": g8_candidate.get(
                                "target_master_flash_segment"
                            ),
                        }
                    )
                if common_candidates:
                    status = "paired_exact_full_grid_candidates"
                elif not same_shape:
                    status = "shape_mismatch_not_paired"
                elif not can_pair_full_grids:
                    status = "non_numeric_or_unparsed_entry_not_paired"
                elif ve_result is None or g8_result is None:
                    status = "not_searched_on_one_or_both_sides"
                elif grid_search_truncated:
                    status = "candidate_search_truncated_no_visible_shared_candidate"
                else:
                    status = "no_shared_full_grid_candidate_under_supported_hypotheses"

            ve_scalar = _inline_numeric_scalar(ve_entry)
            g8_scalar = _inline_numeric_scalar(g8_entry)
            scalar_candidates: list[dict[str, Any]] = []
            scalar_search_truncated = False
            scalar_status = "not_applicable"
            if include_inline_scalars and ve_scalar is not None and g8_scalar is not None:
                ve_payloads = _scalar_encoding_payloads(ve_scalar)
                g8_payloads = _scalar_encoding_payloads(g8_scalar)
                for signature in sorted(ve_payloads.keys() & g8_payloads.keys()):
                    ve_offsets, ve_truncated = _find_exact_offsets(
                        ve_binary_data, ve_payloads[signature]
                    )
                    g8_offsets, g8_truncated = _find_exact_offsets(
                        g8_binary_data, g8_payloads[signature]
                    )
                    scalar_search_truncated |= ve_truncated or g8_truncated
                    fields = signature.split("\0")
                    for offset in sorted(set(ve_offsets) & set(g8_offsets)):
                        ve_segment = master_segment_for_offset(
                            ve_hits["target_binaries"][0]["master_flash_segment_parse"][
                                "segments"
                            ],
                            offset,
                        )
                        g8_segment = master_segment_for_offset(
                            g8_hits["target_binaries"][0]["master_flash_segment_parse"][
                                "segments"
                            ],
                            offset,
                        )
                        scalar_candidates.append(
                            {
                                "status": "paired_exact_scalar_candidate",
                                "target_file_offset": offset,
                                "target_file_offset_hex": f"0x{offset:X}",
                                "encoding": {
                                    "type": fields[0],
                                    "byte_order": fields[1],
                                    "engineering_per_raw": fields[2],
                                },
                                "ve_payload_sha256": hashlib.sha256(
                                    ve_payloads[signature]
                                ).hexdigest(),
                                "g8_payload_sha256": hashlib.sha256(
                                    g8_payloads[signature]
                                ).hexdigest(),
                                "ve_master_flash_segment": (
                                    {
                                        "name": ve_segment["name"],
                                        "segment_id": ve_segment["segment_id"],
                                    }
                                    if ve_segment is not None
                                    else None
                                ),
                                "g8_master_flash_segment": (
                                    {
                                        "name": g8_segment["name"],
                                        "segment_id": g8_segment["segment_id"],
                                    }
                                    if g8_segment is not None
                                    else None
                                ),
                                "side_hit_search_truncated": (
                                    ve_truncated or g8_truncated
                                ),
                            }
                        )
                scalar_candidates = sorted(
                    {
                        (
                            candidate["target_file_offset"],
                            candidate["encoding"]["type"],
                            candidate["encoding"]["byte_order"],
                            candidate["encoding"]["engineering_per_raw"],
                        ): candidate
                        for candidate in scalar_candidates
                    }.values(),
                    key=lambda candidate: (
                        candidate["target_file_offset"],
                        candidate["encoding"]["type"],
                        candidate["encoding"]["byte_order"],
                        candidate["encoding"]["engineering_per_raw"],
                    ),
                )
                scalar_status = (
                    "paired_exact_scalar_candidates"
                    if scalar_candidates
                    else "no_paired_exact_scalar_candidate_under_supported_hypotheses"
                )
            elif include_inline_scalars:
                scalar_status = "not_both_sides_numeric_inline_scalars"

            def side(entry: dict[str, Any] | None, result: dict[str, Any] | None) -> dict[str, Any] | None:
                if entry is None:
                    return None
                return {
                    "entry_ordinal": entry["ordinal"],
                    "calibration_name": entry["calibration_name"],
                    "source_status": entry["status"],
                    "scan_status": _entry_scan_status(entry, result),
                    "dimensions": entry.get("dimensions"),
                    "axes": entry.get("axes"),
                    "cell_units": entry.get("cell_units"),
                    "candidate_count": len(result["candidates"]) if result else 0,
                    "candidate_locations": [
                        {
                            "target_file_offset": candidate["target_file_offset"],
                            "sequence": candidate["sequence"],
                            "data_bytes": candidate["data_bytes"],
                            "encoding_hypotheses": candidate["encoding_hypotheses"],
                            "search_hits_truncated": candidate.get(
                                "search_hits_truncated", False
                            ),
                            "target_master_flash_segment": candidate.get(
                                "target_master_flash_segment"
                            ),
                        }
                        for candidate in (result or {}).get("candidates", [])
                        if candidate["sequence"] in {"row_major", "column_major"}
                    ],
                }

            pairs.append(
                {
                    "calibration_id": calibration_id,
                    "occurrence_index": occurrence_index + 1,
                    "status": status,
                    "same_dimensions": same_shape,
                    "ve_g8_differing_numeric_cells": differing_cells,
                    "paired_full_grid_candidates": common_candidates,
                    "paired_grid_search_truncated": grid_search_truncated,
                    "paired_scalar_candidates": scalar_candidates,
                    "paired_scalar_status": scalar_status,
                    "paired_scalar_search_truncated": scalar_search_truncated,
                    "paired_scalar_address_count": len(
                        {
                            candidate["target_file_offset"]
                            for candidate in scalar_candidates
                        }
                    ),
                    "unique_paired_scalar_address": (
                        len(
                            {
                                candidate["target_file_offset"]
                                for candidate in scalar_candidates
                            }
                        )
                        == 1
                        and not scalar_search_truncated
                    ),
                    "paired_address_count": len(
                        {candidate["target_file_offset"] for candidate in common_candidates}
                    ),
                    "unique_paired_address": (
                        len(
                            {
                                candidate["target_file_offset"]
                                for candidate in common_candidates
                            }
                        )
                        == 1
                        and not grid_search_truncated
                    ),
                    "ve": side(ve_entry, ve_result),
                    "g8": side(g8_entry, g8_result),
                }
            )

    return {
        "schema_version": 1,
        "operation": "paired_efilive_differential_candidates",
        "classification": (
            "Same-offset exact-grid and optional scalar candidates across two user-reported "
            "CSV/image pairs; not verified calibration identities or runtime references."
        ),
        "pairing_provenance": "user-reported CSV-to-image association; not cryptographically bound",
        "sources": {
            "ve": {
                "csv": ve_hits["source_csv"],
                "target_binary": ve_hits["target_binaries"][0],
            },
            "g8": {
                "csv": g8_hits["source_csv"],
                "target_binary": g8_hits["target_binaries"][0],
            },
        },
        "method": {
            "entry_pairing": "calibration ID plus duplicate occurrence order",
            "required_candidate_agreement": (
                "same file offset, complete row/column-major payload length, sequence, "
                "and data type/byte order/scale in both separate image scans"
            ),
            "grid_hit_truncation": (
                "per-payload 16-hit scan cap is reported; unique-address claims are withheld "
                "when either side was truncated"
            ),
            "axes_searched": False,
            "low_information_numeric_grids": (
                "searched under bounded exact hypotheses"
                if include_low_information
                else "explicitly retained as not searched"
            ),
            "low_information_scan_enabled": include_low_information,
            "inline_scalars": (
                "searched by separate bounded exact single-value hypotheses"
                if include_inline_scalars
                else "explicitly retained as not searched"
            ),
            "scalar_integer_widths_bytes": [1, 2, 4, 8],
            "scalar_float_types": ["FLOAT32", "FLOAT64"],
            "scalar_integer_divisors": [
                1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096,
                8192, 16384, 32768, 10, 100, 1000, 10000,
            ],
            "scalar_maximum_hits_retained_per_payload_per_image": 256,
            "scalar_affine_offsets_searched": False,
            "unsearched_or_no_match": (
                "does not imply absence; only the documented exact-grid hypotheses are tested"
            ),
        },
        "summary": {
            "ve_unique_ids": ve_dataset["summary"]["unique_calibration_ids"],
            "g8_unique_ids": g8_dataset["summary"]["unique_calibration_ids"],
            "ve_entry_occurrences": ve_dataset["summary"]["entries"],
            "g8_entry_occurrences": g8_dataset["summary"]["entries"],
            "calibration_ids_in_output": len(calibration_ids_to_compare),
            "entry_occurrence_pairs": len(pairs),
            "pairs_with_shared_full_grid_candidates": sum(
                pair["status"] == "paired_exact_full_grid_candidates" for pair in pairs
            ),
            "pairs_with_unique_shared_address": sum(
                pair["unique_paired_address"] for pair in pairs
            ),
            "pairs_with_truncated_grid_search": sum(
                pair["paired_grid_search_truncated"] for pair in pairs
            ),
            "pairs_not_searched_on_one_or_both_sides": sum(
                pair["status"] == "not_searched_on_one_or_both_sides" for pair in pairs
            ),
            "pairs_with_paired_scalar_candidates": sum(
                pair["paired_scalar_status"] == "paired_exact_scalar_candidates"
                for pair in pairs
            ),
            "pairs_with_truncated_scalar_search": sum(
                pair["paired_scalar_search_truncated"] for pair in pairs
            ),
        },
        "pairs": pairs,
    }
