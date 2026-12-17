import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e38map


CURVE_CSV = (
    "EFILive Calibration Export\n"
    "File,fixture.csv\n\n"
    "B0001,Example signed curve\n"
    "RPM,Degrees\n"
    "0,1.000000\n"
    "100,1.500000\n"
    "200,2.000000\n"
)

GRID_CSV = (
    "EFILive Calibration Export\n"
    "File,fixture.csv\n\n"
    "B0002,Example table\n"
    ",Air Per Cyl Grams/Cylinder\n"
    "RPM,0.08,0.12\n"
    "600,13.000000,10.500000\n"
    "700,14.000000,9.000000\n"
)

COLUMN_GRID_CSV = (
    "EFILive Calibration Export\n"
    "File,fixture.csv\n\n"
    "B0002,Example column-major table\n"
    ",Air Per Cyl Grams/Cylinder\n"
    "RPM,0.08,0.12,0.16\n"
    "600,13.000000,10.500000,9.000000\n"
    "700,14.000000,12.000000,8.000000\n"
)


class EfiliveXdfExportTests(unittest.TestCase):
    def _fixture(self, folder, csv_text=CURVE_CSV, payload=b"\x00\x02\x00\x03\x00\x04"):
        csv_path = folder / "reference.csv"
        csv_path.write_text(csv_text, encoding="utf-8")
        target_path = folder / "target.bin"
        target_bytes = bytearray(b"\xEE" * 64)
        target_bytes[16 : 16 + len(payload)] = payload
        target_path.write_bytes(target_bytes)
        review = {
            "status": "verified",
            "reviewer": "test reviewer",
            "reviewed_at": "fixture",
            "target_os_id": "12624402",
            "target_segment_id": "fixture-segment",
            "source_csv_sha256": e38map.sha256_file(csv_path),
            "target_bin_sha256": e38map.sha256_file(target_path),
            "entry_ordinal": 1,
            "calibration_id": "B0001" if csv_text == CURVE_CSV else "B0002",
            "target_file_offset": 16,
            "encoding": {
                "element_bits": 16,
                "signed": True,
                "byte_order": "big",
                "engineering_per_raw": "1/2",
            },
            "axes": {
                "x": {
                    "status": "verified",
                    "source_label": "RPM" if csv_text == CURVE_CSV else "Air Per Cyl Grams/Cylinder",
                    "value_count": 3 if csv_text == CURVE_CSV else 2,
                    "independent_evidence": [{"reference": "fixture axis evidence"}],
                }
            },
            "independent_evidence": [{"reference": "fixture mapping evidence"}],
        }
        if csv_text == GRID_CSV:
            review["axes"]["y"] = {
                "status": "verified",
                "source_label": "RPM",
                "value_count": 2,
                "independent_evidence": [{"reference": "fixture row-axis evidence"}],
            }
        review_path = folder / "review.json"
        review_path.write_text(json.dumps(review), encoding="utf-8")
        return csv_path, target_path, review_path, review

    def test_exports_only_exact_reviewed_curve_and_preserves_binary(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            csv_path, target, review_path, _review = self._fixture(folder)
            original_hash = e38map.sha256_file(target)
            output = folder / "reviewed.xdf"

            result = e38map.export_reviewed_efilive_xdf(
                csv_path, target, 1, review_path, output
            )

            parsed = e38map.parse_xdf(output)
            item = parsed["items"][0]
            root = ET.parse(output).getroot()
            embedded = root.find("./XDFTABLE/XDFAXIS[@id='z']/EMBEDDEDDATA")
            self.assertEqual(result["target_file_offset"], 16)
            self.assertEqual((item["address"], item["rows"], item["columns"]), (16, 1, 3))
            self.assertEqual(item["element_bits"], 16)
            self.assertEqual(embedded.get("mmedtypeflags"), "0x01")
            self.assertEqual(
                [label.get("value") for label in root.findall("./XDFTABLE/XDFAXIS[@id='x']/LABEL")],
                ["0", "100", "200"],
            )
            self.assertEqual(root.find("./XDFTABLE/XDFAXIS[@id='z']/MATH").get("equation"), "X/2")
            self.assertEqual(e38map.sha256_file(target), original_hash)

    def test_maps_csv_row_and_column_axes_to_xdf_axes(self):
        payload = bytes((26, 21, 28, 18))
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            csv_path, target, review_path, review = self._fixture(
                folder, GRID_CSV, payload
            )
            review["encoding"]["element_bits"] = 8
            review["target_file_offset"] = 20
            review["axes"]["x"]["value_count"] = 2
            review_path.write_text(json.dumps(review), encoding="utf-8")
            target_bytes = bytearray(target.read_bytes())
            target_bytes[16:20] = b"\xEE" * 4
            target_bytes[20:24] = payload
            target.write_bytes(target_bytes)
            review["target_bin_sha256"] = e38map.sha256_file(target)
            review_path.write_text(json.dumps(review), encoding="utf-8")
            output = folder / "grid.xdf"

            e38map.export_reviewed_efilive_xdf(
                csv_path, target, 1, review_path, output
            )

            root = ET.parse(output).getroot()
            self.assertEqual(
                [item.get("value") for item in root.findall("./XDFTABLE/XDFAXIS[@id='x']/LABEL")],
                ["0.08", "0.12"],
            )
            self.assertEqual(
                [item.get("value") for item in root.findall("./XDFTABLE/XDFAXIS[@id='y']/LABEL")],
                ["600", "700"],
            )
            data = root.find("./XDFTABLE/XDFAXIS[@id='z']/EMBEDDEDDATA")
            self.assertEqual((data.get("mmedrowcount"), data.get("mmedcolcount")), ("2", "2"))

    def test_refuses_payload_mismatch_and_unreviewed_axis(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            csv_path, target, review_path, review = self._fixture(
                folder, payload=b"\x00\x02\x00\x03\x00\x05"
            )
            output = folder / "bad.xdf"
            with self.assertRaisesRegex(e38map.MappingError, "do not exactly match"):
                e38map.export_reviewed_efilive_xdf(
                    csv_path, target, 1, review_path, output
                )
            self.assertFalse(output.exists())

            target_bytes = bytearray(target.read_bytes())
            target_bytes[16:22] = b"\x00\x02\x00\x03\x00\x04"
            target.write_bytes(target_bytes)
            review["target_bin_sha256"] = e38map.sha256_file(target)
            review["axes"] = {}
            review_path.write_text(json.dumps(review), encoding="utf-8")
            with self.assertRaisesRegex(e38map.MappingError, "each static X/Y axis"):
                e38map.export_reviewed_efilive_xdf(
                    csv_path, target, 1, review_path, output
                )
            self.assertFalse(output.exists())

    def test_exports_column_major_payload_with_transposed_display_axes(self):
        payload = bytes((26, 28, 21, 24, 18, 16))
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            csv_path, target, review_path, review = self._fixture(
                folder, COLUMN_GRID_CSV, payload
            )
            review["data_order"] = "column_major"
            review["encoding"]["element_bits"] = 8
            review["axes"] = {
                "x": {
                    "status": "verified",
                    "source_label": "RPM",
                    "value_count": 2,
                    "independent_evidence": [{"reference": "fixture row-axis evidence"}],
                },
                "y": {
                    "status": "verified",
                    "source_label": "Air Per Cyl Grams/Cylinder",
                    "value_count": 3,
                    "independent_evidence": [{"reference": "fixture column-axis evidence"}],
                },
            }
            review_path.write_text(json.dumps(review), encoding="utf-8")
            output = folder / "column-major.xdf"

            result = e38map.export_reviewed_efilive_xdf(
                csv_path, target, 1, review_path, output
            )

            root = ET.parse(output).getroot()
            embedded = root.find("./XDFTABLE/XDFAXIS[@id='z']/EMBEDDEDDATA")
            self.assertEqual(result["data_order"], "column_major")
            self.assertEqual((embedded.get("mmedrowcount"), embedded.get("mmedcolcount")), ("3", "2"))
            self.assertEqual(
                [item.get("value") for item in root.findall("./XDFTABLE/XDFAXIS[@id='x']/LABEL")],
                ["600", "700"],
            )
            self.assertEqual(
                [item.get("value") for item in root.findall("./XDFTABLE/XDFAXIS[@id='y']/LABEL")],
                ["0.08", "0.12", "0.16"],
            )

    def test_rejects_stale_hash_wrong_entry_or_little_endian(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            csv_path, target, review_path, review = self._fixture(folder)
            output = folder / "bad-review.xdf"

            review["source_csv_sha256"] = "0" * 64
            review_path.write_text(json.dumps(review), encoding="utf-8")
            with self.assertRaisesRegex(e38map.MappingError, "CSV hash"):
                e38map.export_reviewed_efilive_xdf(
                    csv_path, target, 1, review_path, output
                )

            review["source_csv_sha256"] = e38map.sha256_file(csv_path)
            review["entry_ordinal"] = 2
            review_path.write_text(json.dumps(review), encoding="utf-8")
            with self.assertRaisesRegex(e38map.MappingError, "ordinal mismatch"):
                e38map.export_reviewed_efilive_xdf(
                    csv_path, target, 1, review_path, output
                )

            review["entry_ordinal"] = 1
            review["encoding"]["byte_order"] = "little"
            review_path.write_text(json.dumps(review), encoding="utf-8")
            with self.assertRaisesRegex(e38map.MappingError, "big-endian"):
                e38map.export_reviewed_efilive_xdf(
                    csv_path, target, 1, review_path, output
                )
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
