import sys
import struct
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import efilive_csv


FIXTURE = (
    "EFILive Calibration Export\r\n"
    "File,synthetic-fixture.csv\r\n"
    "Exported,Jan 01 2000,00:00:00\r\n"
    "\r\n"
    "B9001,Synthetic two-column grid\r\n"
    ",Synthetic State\r\n"
    "ECT \xb0C,Mode A,Mode B\r\n"
    "-40,123.000000,123.000000\r\n"
    "-28,123.000000,123.000000\r\n"
    "\r\n"
    "B9002,Synthetic table\r\n"
    ",Synthetic Input Grams/Cylinder\r\n"
    "RPM,0.08,0.12\r\n"
    "0,17.125000,19.750000\r\n"
    "256,21.250000,23.500000\r\n"
    "\r\n"
    "B9001,Synthetic grid duplicate\r\n"
    "ECT \xb0C,Value (RPM)\r\n"
    "-40,123.000000\r\n"
    "\r\n"
    "B9003,0.750000\r\n"
    "\r\n"
    "B9004,Synthetic thresholds\r\n"
    ",.\r\n"
    "Current Gear,Enable,Disable\r\n"
    "1st Gear,17.000000,13.000000\r\n"
    "2nd Gear,29.000000,23.000000\r\n"
    "\r\n"
    "B9005,Synthetic categories\r\n"
    "Cylinder,Value\r\n"
    "Cylinder A,Bank 1\r\n"
    "Cylinder B,Bank 2\r\n"
    "\r\n"
    "B9006,Yes\r\n"
)


class EfiliveCsvTests(unittest.TestCase):
    def test_preserves_duplicate_ids_dimensions_axes_units_and_decimal_tokens(self):
        parsed = efilive_csv.parse_efilive_csv_bytes(
            FIXTURE.encode("cp1252"), "fixture.csv"
        )

        self.assertEqual(parsed["source_encoding"], "cp1252")
        self.assertEqual(parsed["summary"]["entries"], 7)
        self.assertEqual(parsed["summary"]["unique_calibration_ids"], 6)
        self.assertEqual(parsed["summary"]["duplicate_entry_count"], 1)
        self.assertEqual(parsed["summary"]["duplicate_calibration_ids"]["B9001"], [1, 3])

        idle = parsed["entries"][0]
        self.assertEqual(idle["dimensions"], {
            "rows": 2, "columns": 2, "orientation": "row-major source order"
        })
        self.assertEqual(idle["axes"][0]["label"], "ECT °C")
        self.assertEqual(idle["axes"][0]["units"], "°C")
        self.assertEqual(idle["axes"][1]["label"], "Synthetic State")
        self.assertEqual(idle["axes"][1]["value_tokens"], ["Mode A", "Mode B"])
        self.assertEqual(idle["value_tokens"], [
            ["123.000000", "123.000000"],
            ["123.000000", "123.000000"],
        ])

        spark = parsed["entries"][1]
        self.assertEqual(spark["dimensions"]["rows"], 2)
        self.assertEqual(spark["dimensions"]["columns"], 2)
        self.assertEqual(spark["axes"][0]["label"], "RPM")
        self.assertEqual(spark["axes"][1]["label"], "Synthetic Input Grams/Cylinder")
        self.assertEqual(spark["axes"][1]["units"], "Grams/Cylinder")
        self.assertEqual(spark["axes"][1]["value_tokens"], ["0.08", "0.12"])
        self.assertEqual(spark["value_tokens"][0], ["17.125000", "19.750000"])
        self.assertEqual(parsed["entries"][2]["calibration_id"], "B9001")

        scalar = parsed["entries"][3]
        self.assertEqual(scalar["status"], "parsed_inline_scalar")
        self.assertEqual(scalar["value_source"], "inline_name")
        self.assertEqual(scalar["value_tokens"], [["0.750000"]])

        gear = parsed["entries"][4]
        self.assertEqual(gear["dimensions"]["rows"], 2)
        self.assertEqual(gear["dimensions"]["columns"], 2)
        self.assertEqual(gear["axes"][0]["kind"], "categorical")
        self.assertEqual(gear["axes"][0]["value_tokens"], ["1st Gear", "2nd Gear"])
        self.assertEqual(gear["axes"][1]["label"], "Columns")
        self.assertEqual(gear["value_tokens"], [
            ["17.000000", "13.000000"],
            ["29.000000", "23.000000"],
        ])

        banks = parsed["entries"][5]
        self.assertEqual(banks["status"], "parsed_categorical_grid")
        self.assertEqual(banks["dimensions"]["rows"], 2)
        self.assertEqual(banks["value_tokens"], [["Bank 1"], ["Bank 2"]])
        self.assertEqual(banks["axes"][0]["value_tokens"], ["Cylinder A", "Cylinder B"])

        enabled = parsed["entries"][6]
        self.assertEqual(enabled["status"], "parsed_inline_scalar")
        self.assertEqual(enabled["value_kind"], "text")
        self.assertEqual(enabled["value_tokens"], [["Yes"]])

    def test_rejects_csv_without_calibration_sections(self):
        with self.assertRaisesRegex(efilive_csv.EfiliveCsvError, "No EFILive calibration entries"):
            efilive_csv.parse_efilive_csv_bytes(
                b"not an EFILive calibration export\n", "empty.csv"
            )

    def test_utf8_export_is_supported(self):
        data = b"EFILive Calibration Export\nB0001,One\nX,Value (Degrees)\n0,0.399902\n"
        parsed = efilive_csv.parse_efilive_csv_bytes(data, "utf8.csv")
        self.assertEqual(parsed["source_encoding"], "utf-8-sig")
        self.assertEqual(parsed["entries"][0]["value_tokens"], [["0.399902"]])

    def test_exact_payload_search_returns_candidates_not_verified_mappings(self):
        data = (
            "EFILive Calibration Export\n"
            "File,fixture.csv\n"
            "\n"
            "B0001,Example curve\n"
            "RPM,Value (Degrees)\n"
            + "".join(f"{index * 16},{index}.000000\n" for index in range(8))
        ).encode()
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            csv_path = folder / "fixture.csv"
            csv_path.write_bytes(data)
            binary_path = folder / "image.bin"
            values = b"".join(
                struct.pack(">h", index * 2) for index in range(8)
            )
            binary_path.write_bytes(b"\xEE" * 24 + values + b"\xDD" * 24)

            result = efilive_csv.correlate_efilive_csv(
                csv_path, [binary_path], ["B0001"]
            )

        self.assertEqual(result["summary"]["entries_searched"], 1)
        item = result["results"][0]
        self.assertEqual(item["status"], "candidate_matches_found")
        candidate = next(
            candidate
            for candidate in item["candidates"]
            if candidate["target_file_offset"] == 24
            and any(
                encoding["type"] == "SINT16"
                and encoding["byte_order"] == "big"
                and encoding["engineering_per_raw"] == "1/2"
                for encoding in candidate["encoding_hypotheses"]
            )
        )
        self.assertEqual(candidate["status"], "exact_bytes_candidate")
        self.assertIsNone(candidate["target_master_flash_segment"])
        self.assertIn("remain unverified", item["interpretation"])

    def test_paired_correlation_requires_same_full_grid_offset_and_keeps_skips(self):
        def export(name, offset):
            rows = "".join(
                f"{index * 100},{index / 2 + offset:.6f}\n"
                for index in range(8)
            )
            return (
                "EFILive Calibration Export\n"
                f"File,{name}\n\n"
                "B0001,Paired curve\n"
                "RPM,Degrees\n"
                + rows
                + f"\nB0002,{offset + 2:.6f}\n"
            )

        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            ve_csv = folder / "ve.csv"
            g8_csv = folder / "g8.csv"
            ve_csv.write_text(export("ve.csv", 0), encoding="utf-8")
            g8_csv.write_text(export("g8.csv", 1), encoding="utf-8")
            ve_binary = folder / "ve.bin"
            g8_binary = folder / "g8.bin"
            for path, start in ((ve_binary, 0), (g8_binary, 2)):
                data = bytearray(b"\xEE" * 64)
                data[24:40] = b"".join(
                    struct.pack(">h", start + index) for index in range(8)
                )
                data[50:52] = struct.pack(">h", 4 + start)
                path.write_bytes(data)

            result = efilive_csv.pair_efilive_correlations(
                ve_csv,
                ve_binary,
                g8_csv,
                g8_binary,
                ["B0001", "B0002"],
                include_inline_scalars=True,
            )

        curve = next(pair for pair in result["pairs"] if pair["calibration_id"] == "B0001")
        self.assertEqual(curve["status"], "paired_exact_full_grid_candidates")
        self.assertEqual(curve["ve_g8_differing_numeric_cells"], 8)
        candidate = next(
            candidate
            for candidate in curve["paired_full_grid_candidates"]
            if candidate["target_file_offset"] == 24
            and candidate["encoding"]["type"] == "SINT16"
            and candidate["encoding"]["engineering_per_raw"] == "1/2"
        )
        self.assertEqual(candidate["sequence"], "row_major")
        self.assertTrue(curve["unique_paired_address"])

        scalar = next(pair for pair in result["pairs"] if pair["calibration_id"] == "B0002")
        self.assertEqual(scalar["ve"]["scan_status"], "not_searched_parsed_inline_scalar")
        self.assertEqual(scalar["g8"]["scan_status"], "not_searched_parsed_inline_scalar")
        self.assertEqual(scalar["paired_full_grid_candidates"], [])
        self.assertEqual(scalar["paired_scalar_status"], "paired_exact_scalar_candidates")
        self.assertTrue(
            any(
                candidate["target_file_offset"] == 50
                and candidate["encoding"]["type"] == "SINT16"
                and candidate["encoding"]["engineering_per_raw"] == "1/2"
                for candidate in scalar["paired_scalar_candidates"]
            )
        )

    def test_paired_correlation_keeps_duplicate_ids_by_occurrence_order(self):
        def export(name, shift):
            sections = ["EFILive Calibration Export\n", f"File,{name}\n"]
            for label, base in (("First curve", 0), ("Second curve", 20)):
                sections.extend(
                    [
                        f"\nB0001,{label}\n",
                        "RPM,Value (Degrees)\n",
                        "".join(
                            f"{index * 100},{(base + index + shift) / 2:.6f}\n"
                            for index in range(8)
                        ),
                    ]
                )
            return "".join(sections)

        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            ve_csv = folder / "ve.csv"
            g8_csv = folder / "g8.csv"
            ve_csv.write_text(export("ve.csv", 0), encoding="utf-8")
            g8_csv.write_text(export("g8.csv", 2), encoding="utf-8")
            binaries = []
            for name, shift in (("ve.bin", 0), ("g8.bin", 2)):
                data = bytearray(b"\xEE" * 96)
                for offset, base in ((24, 0), (40, 20)):
                    data[offset : offset + 16] = b"".join(
                        struct.pack(">h", base + index + shift)
                        for index in range(8)
                    )
                binary = folder / name
                binary.write_bytes(data)
                binaries.append(binary)

            result = efilive_csv.pair_efilive_correlations(
                ve_csv, binaries[0], g8_csv, binaries[1], ["B0001"]
            )

        pairs = result["pairs"]
        self.assertEqual([pair["occurrence_index"] for pair in pairs], [1, 2])
        self.assertEqual([pair["status"] for pair in pairs], [
            "paired_exact_full_grid_candidates",
            "paired_exact_full_grid_candidates",
        ])
        self.assertEqual(
            [
                next(iter({candidate["target_file_offset"] for candidate in pair["paired_full_grid_candidates"]}))
                for pair in pairs
            ],
            [24, 40],
        )

    def test_truncated_side_search_is_not_reported_as_a_negative_match(self):
        def export(name, shift):
            return (
                "EFILive Calibration Export\n"
                f"File,{name}\n\n"
                "B0001,Repeated payload\n"
                "RPM,Value (Degrees)\n"
                + "".join(
                    f"{index * 100},{(index + shift) / 2:.6f}\n"
                    for index in range(8)
                )
            )

        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            ve_csv = folder / "ve.csv"
            g8_csv = folder / "g8.csv"
            ve_csv.write_text(export("ve.csv", 0), encoding="utf-8")
            g8_csv.write_text(export("g8.csv", 2), encoding="utf-8")
            payloads = {
                name: b"".join(struct.pack(">b", index + shift) for index in range(8))
                for name, shift in (("ve", 0), ("g8", 2))
            }
            ve_binary = bytearray(b"\xEE" * 320)
            g8_binary = bytearray(b"\xEE" * 320)
            for repetition in range(17):
                offset = 16 + repetition * 16
                ve_binary[offset : offset + 8] = payloads["ve"]
            g8_binary[16 + 16 * 16 : 16 + 16 * 16 + 8] = payloads["g8"]
            ve_path = folder / "ve.bin"
            g8_path = folder / "g8.bin"
            ve_path.write_bytes(ve_binary)
            g8_path.write_bytes(g8_binary)

            result = efilive_csv.pair_efilive_correlations(
                ve_csv, ve_path, g8_csv, g8_path, ["B0001"]
            )

        pair = result["pairs"][0]
        self.assertEqual(
            pair["status"],
            "candidate_search_truncated_no_visible_shared_candidate",
        )
        self.assertTrue(pair["paired_grid_search_truncated"])
        self.assertFalse(pair["unique_paired_address"])

    def test_low_information_grid_search_is_opt_in_and_explicit(self):
        def export(name, value):
            return (
                "EFILive Calibration Export\n"
                f"File,{name}\n\n"
                "B0001,Constant curve\n"
                "RPM,Value (Degrees)\n"
                + "".join(f"{index * 100},{value:.6f}\n" for index in range(8))
            )

        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            ve_csv = folder / "ve.csv"
            g8_csv = folder / "g8.csv"
            ve_csv.write_text(export("ve.csv", 1.0), encoding="utf-8")
            g8_csv.write_text(export("g8.csv", 2.0), encoding="utf-8")
            ve_binary = folder / "ve.bin"
            g8_binary = folder / "g8.bin"
            for path, raw_value in ((ve_binary, 2), (g8_binary, 4)):
                data = bytearray(b"\xEE" * 64)
                data[24:40] = struct.pack(">h", raw_value) * 8
                path.write_bytes(data)

            skipped = efilive_csv.pair_efilive_correlations(
                ve_csv, ve_binary, g8_csv, g8_binary, ["B0001"]
            )
            searched = efilive_csv.pair_efilive_correlations(
                ve_csv,
                ve_binary,
                g8_csv,
                g8_binary,
                ["B0001"],
                include_low_information=True,
            )

        self.assertEqual(
            skipped["pairs"][0]["ve"]["scan_status"],
            "not_searched_low_information_numeric_grid",
        )
        self.assertEqual(
            skipped["pairs"][0]["status"], "not_searched_on_one_or_both_sides"
        )
        self.assertTrue(searched["method"]["low_information_scan_enabled"])
        self.assertEqual(
            searched["pairs"][0]["status"], "paired_exact_full_grid_candidates"
        )
        self.assertTrue(
            any(
                candidate["target_file_offset"] == 24
                and candidate["encoding"]["type"] == "SINT16"
                and candidate["encoding"]["engineering_per_raw"] == "1/2"
                for candidate in searched["pairs"][0]["paired_full_grid_candidates"]
            )
        )

    def test_paired_grid_candidates_require_matching_dimensions(self):
        values = [f"{(index + 1) / 2:.6f}" for index in range(8)]
        ve_export = (
            "EFILive Calibration Export\nFile,ve.csv\n\n"
            "B0001,Vertical\nRPM,Value (Degrees)\n"
            + "".join(f"{index * 100},{value}\n" for index, value in enumerate(values))
        )
        g8_export = (
            "EFILive Calibration Export\nFile,g8.csv\n\n"
            "B0001,Horizontal\n"
            "RPM," + ",".join(str(index * 100) for index in range(8)) + "\n"
            "0," + ",".join(values) + "\n"
        )
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            ve_csv = folder / "ve.csv"
            g8_csv = folder / "g8.csv"
            ve_csv.write_text(ve_export, encoding="utf-8")
            g8_csv.write_text(g8_export, encoding="utf-8")
            payload = b"".join(struct.pack(">h", index + 1) for index in range(8))
            ve_binary = folder / "ve.bin"
            g8_binary = folder / "g8.bin"
            for path in (ve_binary, g8_binary):
                path.write_bytes(b"\xEE" * 24 + payload + b"\xDD" * 24)

            result = efilive_csv.pair_efilive_correlations(
                ve_csv, ve_binary, g8_csv, g8_binary, ["B0001"]
            )

        pair = result["pairs"][0]
        self.assertFalse(pair["same_dimensions"])
        self.assertEqual(pair["status"], "shape_mismatch_not_paired")
        self.assertEqual(pair["paired_full_grid_candidates"], [])


if __name__ == "__main__":
    unittest.main()
