# SPDX-License-Identifier: GPL-3.0-only
"""Read-only parser for the six E38 2 MiB master-flash segments."""

from __future__ import annotations

from typing import Any


IMAGE_SIZE = 0x200000
TABLE_OFFSET = 0x10000
LAYOUT = (
    (0x24, 0x28, "Operating System"),
    (0x48, 0x4C, "Engine Operations"),
    (0x6B, 0x6F, "Engine Diagnostics"),
    (0x8E, 0x92, "Fuel System"),
    (0xB1, 0xB5, "System"),
    (0xD4, 0xD8, "Speedometer"),
)


class E38SegmentError(ValueError):
    """Raised when an E38 master-segment table cannot be safely parsed."""


def _u16be(data: bytes | bytearray, offset: int) -> int:
    return int.from_bytes(data[offset : offset + 2], "big")


def _u32be(data: bytes | bytearray, offset: int) -> int:
    return int.from_bytes(data[offset : offset + 4], "big")


def _segment_sum(data: bytes | bytearray, start: int, end_inclusive: int) -> int:
    total = sum(
        _u16be(data, offset)
        for offset in range(start + 2, end_inclusive + 1, 2)
    )
    return (-total) & 0xFFFF


def _crc16_gm(
    crc: int, data: bytes | bytearray, start: int, end_inclusive: int
) -> int:
    for byte in data[start : end_inclusive + 1]:
        crc ^= byte
        for _ in range(8):
            crc = ((crc >> 1) ^ 0xA001) if crc & 1 else crc >> 1
    return crc & 0xFFFF


def _segment_cvn(data: bytes | bytearray, start: int, end_inclusive: int) -> int:
    crc = _crc16_gm(0, data, start + 2, start + 0x1D)
    crc = _crc16_gm(crc, data, start + 0x20, end_inclusive)
    return ((crc & 0xFF) << 8) | (crc >> 8)


def parse_e38_master_segments(data: bytes) -> dict[str, Any]:
    """Parse PCM Hammer's E38 master-flash partition table and integrity fields.

    The returned partition names do not assert EFILive calibration-section names.
    """
    if len(data) != IMAGE_SIZE:
        raise E38SegmentError(
            f"E38 master-segment parsing requires a 0x200000-byte image; got 0x{len(data):X}"
        )

    segments: list[dict[str, Any]] = []
    previous_end: int | None = None
    for index, (start_field, end_field, name) in enumerate(LAYOUT):
        start = _u32be(data, TABLE_OFFSET + start_field)
        end = _u32be(data, TABLE_OFFSET + end_field)
        number = index + 1
        if start >= len(data) or end >= len(data):
            raise E38SegmentError(
                f"segment {number} range is out of bounds: 0x{start:X}-0x{end:X}"
            )
        if start & 1 or not end & 1:
            raise E38SegmentError(
                f"segment {number} is not word-aligned: 0x{start:X}-0x{end:X}"
            )
        if end <= start or end - start < 0x24:
            raise E38SegmentError(
                f"segment {number} range is invalid or too short: 0x{start:X}-0x{end:X}"
            )
        if previous_end is not None and start <= previous_end:
            raise E38SegmentError(
                f"segment {number} overlaps or is out of order after 0x{previous_end:X}"
            )

        id_raw = data[start + 0x0E : start + 0x16]
        try:
            id_ascii = id_raw.decode("ascii")
        except UnicodeDecodeError:
            id_ascii = id_raw.decode("ascii", errors="replace")
        segment_id = id_ascii if len(id_ascii) == 8 and id_ascii.isdigit() else None
        stored_sum = _u16be(data, start)
        stored_cvn = _u16be(data, start + 0x1E)
        computed_sum = _segment_sum(data, start, end)
        computed_cvn = _segment_cvn(data, start, end)
        segments.append(
            {
                "name": name,
                "block_type": "operating_system" if index == 0 else "calibration",
                "segment_id_ascii": id_ascii,
                "segment_id": segment_id,
                "start": start,
                "end_inclusive": end,
                "size_bytes": end - start + 1,
                "contiguous_from_previous": (
                    None if previous_end is None else start == previous_end + 1
                ),
                "stored_sum": stored_sum,
                "computed_sum": computed_sum,
                "sum_matches": stored_sum == computed_sum,
                "stored_cvn": stored_cvn,
                "computed_cvn": computed_cvn,
                "cvn_matches": stored_cvn == computed_cvn,
            }
        )
        previous_end = end

    return {
        "schema_version": 1,
        "format": "E38 2 MiB master-flash segments",
        "metadata_source": {
            "implementation": "PCM Hammer FileValidator.GetE38MasterSegments",
            "repository_commit": "a8c8d9cbadd9eb3e7c4aabdcdaa3302bcf56ebd6",
            "source_path": "Apps/PcmLibrary/Misc/FileValidator.cs",
        },
        "segment_table_offset": TABLE_OFFSET,
        "segment_table_order_validated": True,
        "ranges_contiguous": all(
            segment["contiguous_from_previous"] is True
            for segment in segments[1:]
        ),
        "all_sums_match": all(segment["sum_matches"] for segment in segments),
        "all_cvns_match": all(segment["cvn_matches"] for segment in segments),
        "segments": segments,
        "interpretation_limit": (
            "These are PCM master-flash partition labels; they are not an EFILive "
            "calibration-section map or proof of table semantics."
        ),
    }


def repair_e38_master_integrity(data: bytes, expected_os_id: str) -> bytes:
    """Return a copy with only the six PCM Hammer E38 Sum/CVN fields recalculated.

    This mirrors the cited FileValidator algorithms; it does not establish image
    authenticity, calibration correctness, or flashability.
    """
    if (
        not isinstance(expected_os_id, str)
        or len(expected_os_id) != 8
        or not expected_os_id.isdigit()
    ):
        raise E38SegmentError("expected_os_id must be an eight-digit OS identifier")

    before = parse_e38_master_segments(data)
    if before["segments"][0]["segment_id"] != expected_os_id:
        raise E38SegmentError(
            f"OS identifier mismatch: expected {expected_os_id}, "
            f"found {before['segments'][0]['segment_id']}"
        )
    if not before["ranges_contiguous"]:
        raise E38SegmentError("master-flash segment ranges are not contiguous")

    repaired = bytearray(data)
    for segment in before["segments"]:
        start = segment["start"]
        end = segment["end_inclusive"]
        cvn = _segment_cvn(repaired, start, end)
        repaired[start + 0x1E : start + 0x20] = cvn.to_bytes(2, "big")
        # The word sum covers the CVN field, so it must be written second.
        checksum = _segment_sum(repaired, start, end)
        repaired[start : start + 2] = checksum.to_bytes(2, "big")

    result = bytes(repaired)
    after = parse_e38_master_segments(result)
    if not after["all_sums_match"] or not after["all_cvns_match"]:
        raise E38SegmentError("repaired image failed post-repair integrity verification")
    if (
        after["segments"][0]["segment_id"] != expected_os_id
        or [
            (segment["start"], segment["end_inclusive"])
            for segment in after["segments"]
        ]
        != [
            (segment["start"], segment["end_inclusive"])
            for segment in before["segments"]
        ]
    ):
        raise E38SegmentError("repair changed the OS identifier or segment layout")
    return result


def master_segment_for_offset(
    segments: list[dict[str, Any]], offset: int
) -> dict[str, Any] | None:
    for segment in segments:
        if segment["start"] <= offset <= segment["end_inclusive"]:
            return segment
    return None
