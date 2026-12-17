import json
import sys
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e38map


XDF_TEXT = """<?xml version="1.0"?>
<XDFFORMAT>
  <XDFHEADER>
    <deftitle>E38 OS 12624402 test</deftitle>
    <description>Offline fixture</description>
  </XDFHEADER>
  <XDFTABLE uniqueid="0x1">
    <title>Example idle curve</title>
    <description>Test-only definition.</description>
    <XDFAXIS id="x">
      <indexcount>3</indexcount><units>rpm</units>
      <LABEL index="0" value="0" /><LABEL index="1" value="100" />
      <LABEL index="2" value="200" />
    </XDFAXIS>
    <EMBEDDEDDATA mmedaddress="0x8" mmedelementsizebits="16"
      mmedrowcount="1" mmedcolcount="3" mmedtypeflags="0x01" />
  </XDFTABLE>
  <XDFCONSTANT uniqueid="0x2">
    <title>Test scalar</title>
    <EMBEDDEDDATA mmedaddress="0x20" mmedelementsizebits="8"
      mmedrowcount="1" mmedcolcount="1" mmedtypeflags="0x00" />
  </XDFCONSTANT>
</XDFFORMAT>
"""

AXIS_XDF = """<?xml version="1.0"?>
<XDFFORMAT>
  <XDFHEADER><deftitle>OS 12624402 fixture</deftitle></XDFHEADER>
  <XDFTABLE uniqueid="0x1">
    <title>Embedded axes and cells</title>
    <XDFAXIS id="x"><indexcount>3</indexcount>
      <EMBEDDEDDATA mmedaddress="0x10" mmedelementsizebits="16"
                    mmedrowcount="1" mmedcolcount="3" />
    </XDFAXIS>
    <XDFAXIS id="y"><indexcount>2</indexcount>
      <EMBEDDEDDATA mmedaddress="0x18" mmedelementsizebits="16"
                    mmedrowcount="1" mmedcolcount="2" />
    </XDFAXIS>
    <XDFAXIS id="z">
      <EMBEDDEDDATA mmedaddress="0x20" mmedelementsizebits="16"
                    mmedrowcount="2" mmedcolcount="3" />
    </XDFAXIS>
  </XDFTABLE>
  <XDFCONSTANT uniqueid="0x2"><title>Scalar</title>
    <EMBEDDEDDATA mmedaddress="0x2" mmedelementsizebits="8" />
  </XDFCONSTANT>
</XDFFORMAT>
"""


def write_rule(path: Path, *, segments: str = "", validation: str = "") -> None:
    root = ET.Element("ArrayOfTableSeek")
    rule = ET.SubElement(root, "TableSeek")
    fields = {
        "Name": "Synthetic rule",
        "SearchStr": "AA # 03",
        "Rows": "1",
        "Columns": "1",
        "DataType": "UBYTE",
        "Offset": "0",
        "UseHit": "1",
        "MSB": "true",
        "RowMajor": "true",
        "Segments": segments,
        "ValidationSearchStr": validation,
    }
    for key, value in fields.items():
        ET.SubElement(rule, key).text = value
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


class JsonOutputTests(unittest.TestCase):
    def test_writes_incremental_valid_json_with_trailing_newline(self):
        value = {"calibrations": [{"id": "B5128", "name": "Spark"}]}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp, "result.json")
            e38map._write_json(path, value)
            text = path.read_text(encoding="utf-8")

        self.assertTrue(text.endswith("\n"))
        self.assertIn("\n  ", text)
        self.assertEqual(json.loads(text), value)


class XdfIndexTests(unittest.TestCase):
    def test_selects_z_cells_not_embedded_xy_axes_or_constant(self):
        xdf = e38map.parse_xdf_bytes(AXIS_XDF.encode(), "fixture.xdf")
        table, constant = xdf["items"]
        self.assertEqual((table["address"], table["rows"], table["columns"]), (0x20, 2, 3))
        self.assertEqual(table["data_size_bytes"], 12)
        self.assertEqual([axis["embedded_address"] for axis in table["axes"]], [0x10, 0x18, 0x20])
        self.assertEqual((constant["address"], constant["data_size_bytes"]), (2, 1))

    def test_rejects_table_without_cells_instead_of_using_an_axis(self):
        malformed = AXIS_XDF.replace('id="z"', 'id="missing-z"')
        with self.assertRaisesRegex(e38map.MappingError, "no recognized cell data"):
            e38map.parse_xdf_bytes(malformed.encode(), "fixture.xdf")

    def test_rejects_unsupported_strided_cells(self):
        malformed = AXIS_XDF.replace('mmedaddress="0x20"', 'mmedaddress="0x20" mmedmajorstridebits="32"')
        with self.assertRaisesRegex(e38map.MappingError, "strides"):
            e38map.parse_xdf_bytes(malformed.encode(), "fixture.xdf")

    def test_rejects_nonzero_base_offset(self):
        xdf = AXIS_XDF.replace("<XDFHEADER>", '<XDFHEADER><BASEOFFSET offset="0x100" subtract="0" />')
        with self.assertRaisesRegex(e38map.MappingError, "base offsets"):
            e38map.parse_xdf_bytes(xdf.encode(), "fixture.xdf")

    def test_extracts_os_shape_and_axis_without_inventing_segment(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp, "fixture.xdf")
            path.write_text(XDF_TEXT, encoding="utf-8")
            document = e38map.parse_xdf(path)

        self.assertEqual(document["os_id"], "12624402")
        self.assertEqual(document["calibration_segment"], None)
        self.assertEqual(len(document["items"]), 2)
        curve = document["items"][0]
        self.assertEqual(curve["address"], 8)
        self.assertEqual(curve["data_size_bytes"], 6)
        self.assertEqual(curve["axes"][0]["units"], "rpm")
        self.assertEqual(
            [label["value"] for label in curve["axes"][0]["labels"]],
            ["0", "100", "200"],
        )

    def test_catalog_reads_xdf_from_zip_and_groups_filename_os_label(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            archive_path = folder / "definitions.zip"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("E38_12624402_map.xdf", XDF_TEXT)
                archive.writestr("broken.xdf", "not valid XML")
            (folder / "E38_12624402_READ.bin").write_bytes(b"\x00" * 64)

            catalog = e38map.build_catalog(folder)

        self.assertEqual(catalog["summary"]["xdf_files"], 1)
        self.assertEqual(catalog["summary"]["zip_archives"], 1)
        self.assertEqual(catalog["summary"]["archive_warnings"], 1)
        self.assertEqual(catalog["summary"]["unique_xdf_item_descriptors"], 2)
        self.assertEqual(
            catalog["summary"]["binary_groups_by_labeled_os"]["12624402"][
                "segments"
            ],
            {"unknown": 1},
        )
        self.assertIn("!E38_12624402_map.xdf", catalog["xdf_files"][0]["path"])


class RelocationTests(unittest.TestCase):
    def test_repeated_exact_and_anchor_limits_are_reported(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            xdf = folder / "fixture.xdf"
            xdf.write_text(XDF_TEXT.replace('mmedelementsizebits="16"', 'mmedelementsizebits="8"'), encoding="utf-8")
            source = bytearray(b"\xEE" * 64)
            source[8:11] = b"\x11\x11\x11"
            target = b"\x11" * 2000
            src, dst = folder / "source.bin", folder / "target.bin"
            src.write_bytes(source)
            dst.write_bytes(target)
            result = e38map.locate_relocations(xdf, src, dst)
        table = result["items"][0]
        self.assertEqual(table["candidate_count"], 500)
        self.assertTrue(table["search"]["exact_occurrences_truncated"])
        self.assertTrue(table["search"]["search_limited"])
        self.assertTrue(any(a.get("skipped_reason") == "occurrence limit reached" for a in table["search"]["anchors"]))
        self.assertTrue(all(c["ambiguous"] for c in table["candidates"]))

    def test_matching_reads_z_payload_with_embedded_axes(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            xdf = folder / "fixture.xdf"
            xdf.write_text(AXIS_XDF, encoding="utf-8")
            src, dst = folder / "source.bin", folder / "target.bin"
            source = bytearray(b"\xCC" * 128)
            source[0x10:0x16] = b"\x01\x02\x03\x04\x05\x06"
            source[0x20:0x2C] = bytes.fromhex("112233445566778899aabbcc")
            target = bytearray(b"\xDD" * 256)
            target[0x80:0x8C] = source[0x20:0x2C]
            src.write_bytes(source)
            dst.write_bytes(target)
            result = e38map.locate_relocations(xdf, src, dst)
        table = result["items"][0]
        self.assertEqual(table["source_address"], 0x20)
        self.assertEqual(table["source_shape"], [2, 3])
        self.assertEqual(table["source_data_size_bytes"], 12)
        self.assertTrue(any(c["target_offset"] == 0x80 and c["exact_payload"] for c in table["candidates"]))

    def _fixture(self, folder: Path):
        xdf_path = folder / "fixture.xdf"
        xdf_path.write_text(XDF_TEXT, encoding="utf-8")
        source = bytearray(b"\xCC" * 64)
        source[8:14] = b"\x01\x00\x02\x00\x03\x00"
        source[0x20] = 0x7F
        target = bytearray(b"\xDD" * 96)
        target[40:46] = source[8:14]
        source_path = folder / "source.bin"
        target_path = folder / "target.bin"
        source_path.write_bytes(source)
        target_path.write_bytes(target)
        return xdf_path, source_path, target_path

    def test_finds_content_identical_relocated_table_as_candidate(self):
        with tempfile.TemporaryDirectory() as temp:
            xdf, source, target = self._fixture(Path(temp))
            result = e38map.locate_relocations(xdf, source, target)

        curve = next(item for item in result["items"] if item["source_kind"] == "table")
        self.assertEqual(curve["candidate_count"], 1)
        self.assertEqual(curve["candidates"][0]["target_offset"], 40)
        self.assertTrue(curve["candidates"][0]["exact_payload"])
        self.assertEqual(curve["candidates"][0]["status"], "candidate")
        self.assertEqual(result["summary"]["verified_mappings"], 0)

    def test_anchor_similarity_never_promotes_to_verified(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            xdf = folder / "fixture.xdf"
            anchor_xdf = XDF_TEXT.replace('mmedelementsizebits="16"', 'mmedelementsizebits="8"')
            anchor_xdf = anchor_xdf.replace('mmedcolcount="3"', 'mmedcolcount="6"')
            xdf.write_text(anchor_xdf, encoding="utf-8")
            source = bytearray(b"\xCC" * 64)
            source[8:14] = b"\x01\x02\x03\x04\x05\x06"
            target = bytearray(b"\xDD" * 96)
            target[40:46] = b"\x01\x02\x03\x99\x05\x06"
            source_path = folder / "source.bin"
            target_path = folder / "target.bin"
            source_path.write_bytes(source)
            target_path.write_bytes(target)

            result = e38map.locate_relocations(xdf, source_path, target_path)
        curve = next(item for item in result["items"] if item["source_kind"] == "table")
        found = next(
            candidate
            for candidate in curve["candidates"]
            if candidate["target_offset"] == 40
        )
        self.assertFalse(found["exact_payload"])
        self.assertEqual(found["status"], "candidate")
        self.assertLess(found["equal_cell_fraction"], 1)

    def test_duplicate_payload_is_explicitly_ambiguous(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            xdf, source, _target = self._fixture(folder)
            target = bytearray(b"\xDD" * 96)
            payload = source.read_bytes()[8:14]
            target[20:26] = payload
            target[40:46] = payload
            target_path = folder / "target-duplicates.bin"
            target_path.write_bytes(target)
            result = e38map.locate_relocations(xdf, source, target_path)
        curve = next(item for item in result["items"] if item["source_kind"] == "table")
        self.assertEqual(curve["candidate_count"], 2)
        self.assertTrue(all(c["ambiguous"] for c in curve["candidates"]))


class TableSeekTests(unittest.TestCase):
    def test_signature_pointer_and_payload_are_candidate_only(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            binary = bytearray(b"\xCC" * 128)
            binary[20:23] = b"\xAA\x0F\x03"
            binary_path = folder / "image.bin"
            binary_path.write_bytes(binary)
            rules_path = folder / "rules.xml"
            write_rule(rules_path)
            result = e38map.scan_table_seek(binary_path, rules_path)

        candidate = result["rules"][0]["candidates"][0]
        self.assertEqual(result["rules"][0]["status"], "candidate")
        self.assertEqual(candidate["signature_file_offset"], 20)
        self.assertEqual(candidate["resolved_address"], 21)
        self.assertEqual(candidate["payload_sha256"], e38map.sha256_bytes(b"\x0F"))
        self.assertIn("not PowerPC disassembly", result["rules"][0]["interpretation"])

    def test_rule_with_unmapped_segment_does_not_guess_address(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            binary = bytearray(b"\xCC" * 128)
            binary[20:23] = b"\xAA\x0F\x03"
            binary_path = folder / "image.bin"
            binary_path.write_bytes(binary)
            rules_path = folder / "rules.xml"
            write_rule(rules_path, segments="1")
            result = e38map.scan_table_seek(binary_path, rules_path)

        self.assertEqual(
            result["rules"][0]["status"], "blocked_unresolved_segment_scope"
        )
        self.assertEqual(result["rules"][0]["candidates"], [])

    def test_validation_gate_rejects_missing_reference(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            binary = bytearray(b"\xCC" * 128)
            binary[20:23] = b"\xAA\x0F\x03"
            binary_path = folder / "image.bin"
            binary_path.write_bytes(binary)
            rules_path = folder / "rules.xml"
            write_rule(rules_path, validation="AB @ @ @ @")
            result = e38map.scan_table_seek(binary_path, rules_path)

        self.assertEqual(result["rules"][0]["status"], "unresolved")
        self.assertEqual(result["rules"][0]["candidates"], [])


class ExportGateTests(unittest.TestCase):
    def test_rejects_nondefault_xdf_link(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            xdf, source, target = RelocationTests()._fixture(folder)
            xdf.write_text(XDF_TEXT.replace("<title>Example idle curve</title>",
                           '<title>Example idle curve</title><DALINK index="1" />'), encoding="utf-8")
            analysis = e38map.locate_relocations(xdf, source, target)
            candidate = analysis["items"][0]["candidates"][0]
            analysis_path = folder / "analysis.json"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            review = {
                "candidate_id": candidate["candidate_id"], "status": "verified",
                "reviewer": "fixture", "reviewed_at": "fixture", "target_os_id": "fixture",
                "target_segment_id": "fixture", "source_xdf_sha256": e38map.sha256_file(xdf),
                "target_bin_sha256": e38map.sha256_file(target),
                "independent_evidence": [{"reference": "fixture"}],
            }
            review_path = folder / "review.json"
            review_path.write_text(json.dumps(review), encoding="utf-8")
            with self.assertRaisesRegex(e38map.MappingError, "non-default XDF links"):
                e38map.export_reviewed_xdf(
                    analysis_path, xdf, target, candidate["candidate_id"], review_path, folder / "out.xdf"
                )

    def test_axes_require_individually_reviewed_mappings_and_export_z_cells(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            xdf = folder / "fixture.xdf"
            xdf.write_text(AXIS_XDF, encoding="utf-8")
            source = bytearray(b"\xCC" * 128)
            source[0x20:0x2C] = bytes.fromhex("112233445566778899aabbcc")
            target = bytearray(b"\xDD" * 256)
            target[0x80:0x8C] = source[0x20:0x2C]
            src, dst = folder / "source.bin", folder / "target.bin"
            src.write_bytes(source)
            dst.write_bytes(target)
            analysis = e38map.locate_relocations(xdf, src, dst)
            item = analysis["items"][0]
            candidate = next(c for c in item["candidates"] if c["target_offset"] == 0x80)
            analysis_path = folder / "analysis.json"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            review = {
                "candidate_id": candidate["candidate_id"],
                "status": "verified",
                "reviewer": "fixture",
                "reviewed_at": "fixture",
                "target_os_id": "fixture",
                "target_segment_id": "fixture",
                "source_xdf_sha256": e38map.sha256_file(xdf),
                "target_bin_sha256": e38map.sha256_file(dst),
                "independent_evidence": [{"reference": "fixture evidence"}],
            }
            review_path = folder / "review.json"
            output = folder / "out.xdf"

            def export():
                review_path.write_text(json.dumps(review), encoding="utf-8")
                e38map.export_reviewed_xdf(
                    analysis_path, xdf, dst, candidate["candidate_id"], review_path, output
                )

            with self.assertRaisesRegex(e38map.MappingError, "target-axis mapping"):
                export()
            review["target_axes"] = {
                "x": {"status": "verified", "source_offset": 0x10, "target_offset": 0x60,
                      "independent_evidence": [{"reference": "fixture x evidence"}]},
                "y": {"status": "verified", "source_offset": 0x18, "target_offset": 0x70,
                      "independent_evidence": [{"reference": "fixture y evidence"}]},
            }
            review["target_axes"]["y"]["target_offset"] = 254
            with self.assertRaisesRegex(e38map.MappingError, "axis y mapping"):
                export()
            review["target_axes"]["y"]["target_offset"] = 0x70
            review["target_axes"]["y"]["independent_evidence"] = [{"reference": ""}]
            with self.assertRaisesRegex(e38map.MappingError, "axis y mapping"):
                export()
            review["target_axes"]["y"]["independent_evidence"] = [{"reference": "fixture y evidence"}]
            export()
            tree = ET.parse(output).getroot()
            self.assertEqual(tree.find(".//XDFAXIS[@id='x']/EMBEDDEDDATA").get("mmedaddress"), "0x60")
            self.assertEqual(tree.find(".//XDFAXIS[@id='y']/EMBEDDEDDATA").get("mmedaddress"), "0x70")
            self.assertEqual(tree.find(".//XDFAXIS[@id='z']/EMBEDDEDDATA").get("mmedaddress"), "0x80")
            self.assertEqual(e38map.sha256_file(dst), e38map.sha256_bytes(target))

    def test_rejects_stale_legacy_analysis_even_with_review(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            xdf, source, target = RelocationTests()._fixture(folder)
            analysis = e38map.locate_relocations(xdf, source, target)
            candidate = analysis["items"][0]["candidates"][0]
            analysis["schema_version"] = 1
            analysis_path = folder / "old.json"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            review = {
                "status": "verified", "reviewer": "fixture", "reviewed_at": "fixture",
                "target_os_id": "fixture", "target_segment_id": "fixture",
                "source_xdf_sha256": e38map.sha256_file(xdf),
                "target_bin_sha256": e38map.sha256_file(target),
                "independent_evidence": [{"reference": "fixture"}],
            }
            review_path = folder / "review.json"
            review_path.write_text(json.dumps(review), encoding="utf-8")
            with self.assertRaisesRegex(e38map.MappingError, "stale or unsupported"):
                e38map.export_reviewed_xdf(
                    analysis_path, xdf, target, candidate["candidate_id"], review_path, folder / "out.xdf"
                )

    def test_limited_search_requires_explicit_review_in_addition_to_ambiguity(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            xdf, source, _ = RelocationTests()._fixture(folder)
            analysis = e38map.locate_relocations(xdf, source, source)
            item = analysis["items"][0]
            candidate = item["candidates"][0]
            self.assertTrue(item["search"]["search_limited"])
            analysis_path = folder / "analysis.json"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            review = {
                "candidate_id": candidate["candidate_id"], "status": "verified",
                "reviewer": "fixture", "reviewed_at": "fixture",
                "target_os_id": "fixture", "target_segment_id": "fixture",
                "source_xdf_sha256": e38map.sha256_file(xdf),
                "target_bin_sha256": e38map.sha256_file(source),
                "independent_evidence": [{"reference": "fixture"}],
                "ambiguity_resolved": True,
            }
            review_path = folder / "review.json"
            review_path.write_text(json.dumps(review), encoding="utf-8")
            with self.assertRaisesRegex(e38map.MappingError, "search_limits_reviewed"):
                e38map.export_reviewed_xdf(
                    analysis_path, xdf, source, candidate["candidate_id"], review_path, folder / "out.xdf"
                )

    def test_candidate_cannot_be_exported_without_human_review_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            xdf, source, target = RelocationTests()._fixture(folder)
            analysis = e38map.locate_relocations(xdf, source, target)
            analysis_path = folder / "analysis.json"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            candidate_id = analysis["items"][0]["candidates"][0]["candidate_id"]
            review_path = folder / "review.json"
            review_path.write_text(
                json.dumps(
                    {
                        "status": "candidate",
                        "reviewer": "test",
                        "reviewed_at": "test",
                    }
                ),
                encoding="utf-8",
            )
            output = folder / "export.xdf"

            with self.assertRaisesRegex(e38map.MappingError, "requires a human review"):
                e38map.export_reviewed_xdf(
                    analysis_path, xdf, target, candidate_id, review_path, output
                )
            self.assertFalse(output.exists())

    def test_reviewed_export_is_new_xdf_and_does_not_change_binary(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            xdf, source, target = RelocationTests()._fixture(folder)
            analysis = e38map.locate_relocations(xdf, source, target)
            analysis_path = folder / "analysis.json"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            table = next(item for item in analysis["items"] if item["source_kind"] == "table")
            candidate = table["candidates"][0]
            review_path = folder / "review.json"
            review_path.write_text(
                json.dumps(
                    {
                        "candidate_id": candidate["candidate_id"],
                        "status": "verified",
                        "reviewer": "fixture reviewer",
                        "reviewed_at": "fixture",
                        "target_os_id": "fixture-os",
                        "target_segment_id": "fixture-segment",
                        "source_xdf_sha256": e38map.sha256_file(xdf),
                        "target_bin_sha256": e38map.sha256_file(target),
                        "independent_evidence": [
                            {"reference": "fixture-only evidence"}
                        ],
                    }
                ),
                encoding="utf-8",
            )
            target_hash = e38map.sha256_file(target)
            output = folder / "reviewed.xdf"
            e38map.export_reviewed_xdf(
                analysis_path, xdf, target, candidate["candidate_id"], review_path, output
            )
            exported = ET.parse(output).getroot()
            embedded = exported.find(".//EMBEDDEDDATA")
            self.assertEqual(embedded.get("mmedaddress"), "0x28")
            self.assertEqual(len(exported.findall("./XDFTABLE")), 1)
            self.assertEqual(e38map.sha256_file(target), target_hash)

    def test_ambiguous_candidate_requires_explicit_resolution(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            xdf, source, _target = RelocationTests()._fixture(folder)
            target_bytes = bytearray(b"\xDD" * 96)
            payload = source.read_bytes()[8:14]
            target_bytes[20:26] = payload
            target_bytes[40:46] = payload
            target = folder / "duplicate.bin"
            target.write_bytes(target_bytes)
            analysis = e38map.locate_relocations(xdf, source, target)
            analysis_path = folder / "analysis.json"
            analysis_path.write_text(json.dumps(analysis), encoding="utf-8")
            table = next(item for item in analysis["items"] if item["source_kind"] == "table")
            candidate = table["candidates"][0]
            review = {
                "candidate_id": candidate["candidate_id"],
                "status": "verified",
                "reviewer": "fixture reviewer",
                "reviewed_at": "fixture",
                "target_os_id": "fixture-os",
                "target_segment_id": "fixture-segment",
                "source_xdf_sha256": e38map.sha256_file(xdf),
                "target_bin_sha256": e38map.sha256_file(target),
                "independent_evidence": [{"reference": "fixture"}],
            }
            review_path = folder / "review.json"
            review_path.write_text(json.dumps(review), encoding="utf-8")
            with self.assertRaisesRegex(e38map.MappingError, "ambiguity_resolved"):
                e38map.export_reviewed_xdf(
                    analysis_path,
                    xdf,
                    target,
                    candidate["candidate_id"],
                    review_path,
                    folder / "must-not-exist.xdf",
                )


if __name__ == "__main__":
    unittest.main()
