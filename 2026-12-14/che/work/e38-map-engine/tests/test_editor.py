import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import editor
import e38map
from e38_segments import parse_e38_master_segments


class EditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = editor.synthetic_image()

    def setUp(self):
        self.editor = editor.Editor(self.fixture)

    def test_edit_compare_undo_redo_and_branch_history(self):
        self.assertEqual(self.editor.values("curve")[0]["original"], "-1")
        self.editor.edit("scalar", 0, 0, "9")
        self.editor.edit("curve", 0, 0, "-2.5")
        self.editor.edit("map", 1, 2, "6.25")
        self.assertEqual(self.editor.values("map")[5], {
            "row": 1, "column": 2, "original": "6", "modified": "25/4"
        })
        self.editor.undo()
        self.assertEqual(self.editor.values("map")[5]["modified"], "6")
        self.editor.redo()
        self.assertEqual(self.editor.values("map")[5]["modified"], "25/4")
        self.editor.undo()
        self.editor.edit("scalar", 0, 0, "10")
        with self.assertRaisesRegex(ValueError, "nothing to redo"):
            self.editor.redo()
        self.assertEqual([x["operation"] for x in self.editor.history],
                         ["edit", "edit", "edit", "undo", "redo", "undo", "edit"])

    def test_invalid_values_and_non_fixture_rejected(self):
        for key, row, col, value in (("curve", 0, 0, "0.1"), ("scalar", 0, 0, "256"),
                                     ("map", 2, 0, "1"), ("map", -1, 0, "1")):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.editor.edit(key, row, col, value)
        with self.assertRaisesRegex(ValueError, "exact built-in synthetic"):
            editor.Editor(b"\0" * len(self.fixture))
        self.assertEqual(self.editor.original, self.fixture)
        self.assertEqual(bytes(self.editor.data), self.fixture)

    def test_repair_and_unrelated_byte_guard(self):
        self.editor.edit("curve", 0, 0, "-10")
        output, changes = self.editor.corrected()
        self.assertTrue(parse_e38_master_segments(output)["all_cvns_match"])
        self.assertTrue(parse_e38_master_segments(output)["all_sums_match"])
        self.assertEqual({change["kind"] for change in changes}, {"calibration", "integrity"})
        self.assertEqual(self.editor.original, self.fixture)
        self.editor.data[0x1FFFFF] ^= 1
        with self.assertRaisesRegex(ValueError, "outside synthetic"):
            self.editor.corrected()

    def test_xdf_round_trip_has_axes_sign_and_scaling(self):
        blob = editor.synthetic_xdf()
        parsed = e38map.parse_xdf_bytes(blob, "synthetic.xdf")
        root = ET.fromstring(blob)
        self.assertIn("SYNTHETIC", root.findtext("XDFHEADER/deftitle"))
        curve = parsed["items"][1]
        self.assertEqual(curve["element_type_flags"], "0x01")
        self.assertEqual([x["value"] for x in curve["axes"][0]["labels"]], ["0", "100", "200"])
        self.assertEqual(root.findall("XDFTABLE")[0].find("XDFAXIS[@id='z']/MATH").get("equation"),
                         "X*1/2")
        self.assertEqual((parsed["items"][2]["rows"], parsed["items"][2]["columns"]), (2, 3))

    def test_cli_end_to_end_and_output_guards(self):
        with tempfile.TemporaryDirectory(dir=editor.ROOT) as folder:
            folder = Path(folder)
            output, xdf, report = folder / "result.bin", folder / "fixture.xdf", folder / "report.json"
            commands = (f"set curve 0 0 -3\nshow curve\nundo\nredo\nhistory\n"
                        f"export \"{output}\"\nexport \"{output}\" --correct-checksums\n"
                        f"export \"{output}\" --correct-checksums\nxdf \"{xdf}\"\n"
                        f"save_report \"{report}\"\nquit\n")
            run = subprocess.run([sys.executable, str(Path(editor.__file__)), "synthetic"],
                                 input=commands, text=True, capture_output=True, check=True)
            self.assertIn('"modified": "-3"', run.stdout)
            self.assertIn('"operation": "redo"', run.stdout)
            self.assertIn("explicit --correct-checksums", run.stderr)
            self.assertIn("File exists", run.stderr)
            written = output.read_bytes()
            self.assertTrue(parse_e38_master_segments(written)["all_sums_match"])
            self.assertTrue(parse_e38_master_segments(written)["all_cvns_match"])
            self.assertEqual(int.from_bytes(written[0x10550:0x10552], "big", signed=True), -6)
            self.assertEqual(len(e38map.parse_xdf(xdf)["items"]), 3)
            saved = json.loads(report.read_text(encoding="utf-8"))
            self.assertEqual(saved["modified_sha256"], editor.digest(written))
            self.assertEqual([x["operation"] for x in saved["history"]], ["edit", "undo", "redo"])
            self.assertEqual({x["kind"] for x in saved["changes"]}, {"calibration", "integrity"})
            self.assertEqual(editor.synthetic_image(), self.fixture)
            with self.assertRaises(ValueError):
                editor.write_new(folder.parent.parent / "outside-workspace-test.bin", b"no")

    def test_read_only_identification_and_invalid_identity(self):
        with tempfile.TemporaryDirectory(dir=editor.ROOT) as folder:
            path = Path(folder) / "fixture.bin"
            path.write_bytes(self.fixture)
            before = path.read_bytes()
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                self.assertEqual(editor.main(["inspect", str(path)]), 0)
            result = json.loads(stdout.getvalue())
            self.assertEqual(result["os_id"], editor.OS_ID)
            self.assertFalse(result["editable"])
            self.assertEqual(result["research_status"],
                             "unavailable: research definition is not included")
            self.assertEqual(path.read_bytes(), before)
            damaged = bytearray(self.fixture)
            damaged[0x1000E:0x10016] = b"99999999"
            path.write_bytes(damaged)
            with self.assertRaisesRegex(ValueError, "unsupported OS"):
                editor.load_firmware(path)


if __name__ == "__main__":
    unittest.main()
