"""Read-only checks for the saved OS 12624402 diagnostic-table research."""

import argparse
import bisect
import hashlib
import struct
from pathlib import Path

EXPECTED_SHA256 = "d7bb0384a75ec1a38800e5968833d35edc42e7bdfdcb4e9aa17d6cc9f25e833c"
TABLE_START = 0x13E5E6
TABLE_ENTRIES = 735


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="Local 2 MiB flash image; never modified")
    args = parser.parse_args()
    image = args.image.read_bytes()
    digest = hashlib.sha256(image).hexdigest()
    if len(image) != 0x200000 or digest != EXPECTED_SHA256:
        raise ValueError(f"Image size or SHA-256 differs from research image: {len(image)}, {digest}")

    def expect(offset, hex_bytes):
        expected = bytes.fromhex(hex_bytes)
        if image[offset : offset + len(expected)] != expected:
            raise ValueError(f"Unexpected bytes at 0x{offset:X}")

    # These checks anchor the table interpretation to the identified service,
    # lookup, handler and serialization instructions, not just string matches.
    for offset, raw in (
        (0x1427DE, "22000013c918"),
        (0x13C92C, "8bc30001894300032c1e000389830004"),
        (0x13CAAC, "48001559"),
        (0x13CADC, "819b00027d8803a6387f00054e8000218b7b0006"),
        (0x13CAF8, "39600062"),
        (0x13E008, "38a002de"),
        (0x13E010, "3884e5e6"),
        (0x097AAC, "a8630e803880ec0038a06c00"),
        (0x10EC8C, "a063e160388040004bf04d35"),
        (0x10ECA0, "987f0000"),
        (0x10A6E0, "a084e1603c600024a06317904bf096ed"),
        (0x098034, "3d800024a98c0e80"),
        (0x098050, "3d800040b16ccbda"),
    ):
        expect(offset, raw)

    entries = [
        struct.unpack_from(">HIBB", image, TABLE_START + i * 8)
        for i in range(TABLE_ENTRIES)
    ]
    identifiers = [entry[0] for entry in entries]
    if any(left >= right for left, right in zip(identifiers, identifiers[1:])):
        raise ValueError("Identifier table is not strictly increasing")

    def entry(identifier):
        index = bisect.bisect_left(identifiers, identifier)
        return index, entries[index]

    index, candidate = entry(0x1192)
    if index != 97 or identifiers[index - 1] != 0x1190 or candidate[0] != 0x119C:
        raise ValueError("Unexpected 0x1192 lookup result")
    if entry(0x0005)[1] != (0x0005, 0x097A94, 1, 0):
        raise ValueError("Unexpected 0x0005 entry")
    if entry(0x11C9)[1] != (0x11C9, 0x10EC74, 1, 0):
        raise ValueError("Unexpected 0x11C9 entry")

    print(f"Image SHA-256: {digest}")
    print("0x22 table: 735 sorted entries; 0x1192 absent, between 0x1190 and 0x119C.")
    print("0x0005: handler 0x097A94, one byte, flag 0; reads RAM 0x240E80.")
    print("0x11C9: handler 0x10EC74, one byte, flag 0; reads RAM 0x3FE160.")
    print("All checks are offline byte checks; physical meanings and live support remain unverified.")


if __name__ == "__main__":
    main()
