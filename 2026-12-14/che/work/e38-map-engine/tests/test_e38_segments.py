import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e38map
import e38_segments


RANGES = (
    (0x010000, 0x1BFFFF),
    (0x1C0000, 0x1C15FF),
    (0x1C1600, 0x1C38DF),
    (0x1C38E0, 0x1C3C3F),
    (0x1C3C40, 0x1CD51F),
    (0x1CD520, 0x1FFFFF),
)


def _u16be(data, offset):
    return int.from_bytes(data[offset : offset + 2], "big")


def _store_integrity_fields(data, start, end):
    crc = 0
    for byte in data[start + 2 : start + 0x1E] + data[start + 0x20 : end + 1]:
        crc ^= byte
        for _ in range(8):
            crc = ((crc >> 1) ^ 0xA001) if crc & 1 else crc >> 1
    crc = ((crc & 0xFF) << 8) | (crc >> 8)
    data[start + 0x1E : start + 0x20] = crc.to_bytes(2, "big")

    total = sum(_u16be(data, offset) for offset in range(start + 2, end + 1, 2))
    data[start : start + 2] = ((-total) & 0xFFFF).to_bytes(2, "big")


def _fixture():
    data = bytearray(e38_segments.IMAGE_SIZE)
    for index, (start, end) in enumerate(RANGES):
        start_field, end_field, _name = e38_segments.LAYOUT[index]
        base = e38_segments.TABLE_OFFSET
        data[base + start_field : base + start_field + 4] = start.to_bytes(4, "big")
        data[base + end_field : base + end_field + 4] = end.to_bytes(4, "big")
        segment_id = ("12624402" if index == 0 else f"9000000{index}").encode("ascii")
        data[start + 0x0E : start + 0x16] = segment_id
    for start, end in RANGES:
        _store_integrity_fields(data, start, end)
    return bytes(data)


class E38SegmentTests(unittest.TestCase):
    def test_reads_master_partitions_ids_and_integrity(self):
        result = e38_segments.parse_e38_master_segments(_fixture())
        self.assertEqual(
            [segment["name"] for segment in result["segments"]],
            [
                "Operating System",
                "Engine Operations",
                "Engine Diagnostics",
                "Fuel System",
                "System",
                "Speedometer",
            ],
        )
        self.assertEqual(result["segments"][0]["segment_id"], "12624402")
        self.assertEqual(result["segments"][-1]["start"], 0x1CD520)
        self.assertEqual(result["segments"][-1]["end_inclusive"], 0x1FFFFF)
        self.assertTrue(result["ranges_contiguous"])
        self.assertTrue(result["all_sums_match"])
        self.assertTrue(result["all_cvns_match"])
        self.assertEqual(
            e38_segments.master_segment_for_offset(result["segments"], 0x1F9A66)["name"],
            "Speedometer",
        )

    def test_rejects_bad_size_and_overlapping_ranges(self):
        with self.assertRaisesRegex(e38_segments.E38SegmentError, "requires a 0x200000-byte"):
            e38_segments.parse_e38_master_segments(b"short")

        data = bytearray(_fixture())
        base = e38_segments.TABLE_OFFSET
        start_field = e38_segments.LAYOUT[1][0]
        data[base + start_field : base + start_field + 4] = (0x1BFFFE).to_bytes(4, "big")
        with self.assertRaisesRegex(e38_segments.E38SegmentError, "overlaps or is out of order"):
            e38_segments.parse_e38_master_segments(bytes(data))

    def test_reports_checksum_mismatch_without_relabeling_segment(self):
        data = bytearray(_fixture())
        data[0x1C0100] ^= 0x01
        result = e38_segments.parse_e38_master_segments(bytes(data))
        engine = result["segments"][1]
        self.assertEqual(engine["name"], "Engine Operations")
        self.assertFalse(engine["sum_matches"])
        self.assertFalse(engine["cvn_matches"])

    def test_repairs_only_integrity_fields_on_a_copy(self):
        damaged = bytearray(_fixture())
        damaged[0x1C0100] ^= 0x01
        source = bytes(damaged)
        repaired = e38_segments.repair_e38_master_integrity(source, "12624402")
        result = e38_segments.parse_e38_master_segments(repaired)
        before = e38_segments.parse_e38_master_segments(source)

        allowed = set()
        for segment in before["segments"]:
            allowed.update(range(segment["start"], segment["start"] + 2))
            allowed.update(range(segment["start"] + 0x1E, segment["start"] + 0x20))
        changed = {
            offset
            for offset, (old, new) in enumerate(zip(source, repaired))
            if old != new
        }

        self.assertTrue(result["all_sums_match"])
        self.assertTrue(result["all_cvns_match"])
        self.assertLessEqual(changed, allowed)
        self.assertEqual(source[0x1C0100], repaired[0x1C0100])
        self.assertEqual(source[0x1C0100], damaged[0x1C0100])

    def test_repair_requires_expected_os_and_contiguous_segments(self):
        with self.assertRaisesRegex(e38_segments.E38SegmentError, "OS identifier mismatch"):
            e38_segments.repair_e38_master_integrity(_fixture(), "12607218")

        data = bytearray(_fixture())
        base = e38_segments.TABLE_OFFSET
        next_start = base + e38_segments.LAYOUT[1][0]
        data[next_start : next_start + 4] = (0x1C0002).to_bytes(4, "big")
        with self.assertRaisesRegex(e38_segments.E38SegmentError, "not contiguous"):
            e38_segments.repair_e38_master_integrity(bytes(data), "12624402")

    def test_checksum_cli_writer_preserves_input_and_refuses_overwrite(self):
        damaged = bytearray(_fixture())
        damaged[0x1C0100] ^= 0x01
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_path = root / "source.bin"
            output_path = root / "repaired.bin"
            source_path.write_bytes(damaged)
            source_hash = e38map.sha256_file(source_path)

            report = e38map.repair_e38_master_checksums(
                source_path, output_path, "12624402"
            )

            self.assertEqual(e38map.sha256_file(source_path), source_hash)
            self.assertEqual(report["input_sha256"], source_hash)
            self.assertTrue(report["all_sums_match"])
            self.assertTrue(report["all_cvns_match"])
            self.assertTrue(
                e38_segments.parse_e38_master_segments(
                    output_path.read_bytes()
                )["all_sums_match"]
            )
            with self.assertRaisesRegex(e38map.MappingError, "refusing to overwrite"):
                e38map.repair_e38_master_checksums(
                    source_path, output_path, "12624402"
                )


if __name__ == "__main__":
    unittest.main()
