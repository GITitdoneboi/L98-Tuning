# SPDX-License-Identifier: GPL-3.0-only
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import spdx_policy


class SpdxPolicyTests(unittest.TestCase):
    def test_allowed_identifier_with_common_whitespace(self):
        for text in (
            "# SPDX-License-Identifier: GPL-3.0-only\n",
            "# SPDX-License-Identifier:\tGPL-3.0-only\r\n",
            "# SPDX-License-Identifier:GPL-3.0-only  \n",
        ):
            with self.subTest(text=text):
                self.assertFalse(spdx_policy.requires_license_review(text))

    def test_other_or_malformed_identifiers_require_review(self):
        for identifier in ("MIT", "GPL-3.0-or-later", "GPL-3.0-only-extra",
                           "GPL-3.0-only OR MIT", "", "gpl-3.0-only"):
            with self.subTest(identifier=identifier):
                self.assertTrue(spdx_policy.requires_license_review(
                    f"# SPDX-License-Identifier: {identifier}\n"
                ))

    def test_multiple_identifiers_and_missing_identifier(self):
        self.assertTrue(spdx_policy.requires_license_review(
            "# SPDX-License-Identifier: GPL-3.0-only\n"
            "# SPDX-License-Identifier: MIT\n"
        ))
        self.assertFalse(spdx_policy.requires_license_review("# no SPDX declaration\n"))

    def test_cli_reports_missing_and_nonmatching_declarations(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            allowed = root / "allowed.py"
            other = root / "other.py"
            missing = root / "missing.py"
            allowed.write_text("# SPDX-License-Identifier: GPL-3.0-only\n", encoding="utf-8")
            other.write_text("# SPDX-License-Identifier: MIT\n", encoding="utf-8")
            missing.write_text("# no declaration\n", encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(spdx_policy.main([str(allowed)]), 0)
                self.assertEqual(spdx_policy.main([str(allowed), str(other), str(missing)]), 1)
            self.assertIn("declared SPDX identifier matches", output.getvalue())
            self.assertIn("nonmatching SPDX declaration; review required", output.getvalue())
            self.assertIn("no SPDX declaration; review required", output.getvalue())

    def test_cli_surfaces_missing_and_non_utf8_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            invalid = root / "invalid.py"
            invalid.write_bytes(b"\xff")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                self.assertEqual(spdx_policy.main([str(root / "absent.py"), str(invalid)]), 2)
            self.assertIn("absent.py", errors.getvalue())
            self.assertIn("invalid.py", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
