# SPDX-License-Identifier: GPL-3.0-only
"""Screen SPDX declarations without deciding publication or license rights."""

import argparse
from pathlib import Path
import re
import sys

SPDX_IDENTIFIER = re.compile(r"SPDX-License-Identifier[ \t]*:([^\r\n]*)", re.IGNORECASE)
ALLOWED_IDENTIFIER = "GPL-3.0-only"


def declared_identifiers(text):
    """Return all declared identifiers, retaining malformed and empty values."""
    return tuple(match.group(1).strip() for match in SPDX_IDENTIFIER.finditer(text))


def requires_license_review(text):
    """Flag nonmatching declarations; no declaration retains the prior policy."""
    return any(identifier != ALLOWED_IDENTIFIER for identifier in declared_identifiers(text))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path, help="UTF-8 files to screen")
    args = parser.parse_args(argv)
    result = 0
    for path in args.files:
        try:
            identifiers = declared_identifiers(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError) as exc:
            print(f"{path}: {exc}", file=sys.stderr)
            result = 2
            continue
        if not identifiers:
            print(f"{path}: no SPDX declaration; review required")
            result = max(result, 1)
        elif any(identifier != ALLOWED_IDENTIFIER for identifier in identifiers):
            print(f"{path}: nonmatching SPDX declaration; review required")
            result = max(result, 1)
        else:
            print(f"{path}: declared SPDX identifier matches {ALLOWED_IDENTIFIER}")
    return result


if __name__ == "__main__":
    raise SystemExit(main())
