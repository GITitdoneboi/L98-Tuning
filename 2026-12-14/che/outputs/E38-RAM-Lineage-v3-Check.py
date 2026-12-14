#!/usr/bin/env python3
"""Recheck selected static E38 lineage evidence against two exact images."""

import argparse
import hashlib
import struct
from pathlib import Path


SOURCE = "d7bb0384a75ec1a38800e5968833d35edc42e7bdfdcb4e9aa17d6cc9f25e833c"
TARGET = "6ef498b09329b39361265d42338d5e501655e688bfab3de7de8c032a43da6575"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(image, digest, words, jump_at, jumps):
    require(len(image) == 2097152, "unexpected image size")
    require(hashlib.sha256(image).hexdigest() == digest, "unexpected image hash")
    for offset, expected in words.items():
        actual = struct.unpack_from(">I", image, offset)[0]
        require(actual == expected, f"instruction mismatch at {offset:#x}")
    actual_jumps = struct.unpack_from(">8I", image, jump_at)
    require(actual_jumps == jumps, f"jump-table mismatch at {jump_at:#x}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    source, target = args.source.read_bytes(), args.target.read_bytes()
    check(source, SOURCE, {
        0x170AB8: 0x3FA00040, 0x170AC0: 0x3BBDC906, 0x170AC4: 0xA97D0000,
        0x170B30: 0xB15D0000, 0x170C94: 0x41820028, 0x170C98: 0x39800003,
        0x170C9C: 0xB19D0000, 0x170CC8: 0x41820824, 0x170CCC: 0x39800002,
        0x170CD0: 0xB19D0000, 0x1742A0: 0xB189C906,
        0x17513C: 0xABDECBDA, 0x175184: 0x3880EC00, 0x175188: 0x38A03C00,
        0x175194: 0xB069CC46, 0x174F74: 0xB06CCC4C,
        0x10D000: 0xA063DF0A, 0x10D004: 0x389C0000,
        0x10D0FC: 0xB069DF9E, 0x10D108: 0xB3ECDF9E, 0x1726F0: 0xB3CCC9BA,
        0x173678: 0x4BFFE131, 0x17367C: 0x4BFFEDF5, 0x173684: 0x8929223E,
        0x17368C: 0x40820054, 0x173694: 0xABDEC9BA, 0x17369C: 0xB3CBC962,
        0x1736B8: 0x7D5F2AAE, 0x1736C0: 0x7D5E2B2E, 0x1736E4: 0xABFF9552,
        0x173718: 0x48000589, 0x17371C: 0x48000A0D,
    }, 0x170AEC, (0x170CF0, 0x170D1C, 0x170D70, 0x170E54,
                  0x171078, 0x170B0C, 0x1714EC, 0x171304))
    check(target, TARGET, {
        0x1530CC: 0x3FC00040, 0x1530D4: 0x3BDEC91A, 0x1530D8: 0xA97E0000,
        0x153144: 0xB15E0000, 0x15323C: 0x41820028, 0x153240: 0x39800003,
        0x153244: 0xB19E0000, 0x153270: 0x41820740, 0x153274: 0x39800002,
        0x153278: 0xB19E0000, 0x15660C: 0xB189C91A,
        0x156CE8: 0xABDECB96, 0x156D30: 0x3880EC00, 0x156D34: 0x38A03C00,
        0x156D40: 0xB06BCC76, 0x156AE4: 0xB06CCC7C,
        0xFD0B4: 0xB06CDF1E, 0xFD0C0: 0xB3ECDF1E,
        0x156234: 0x4BFFDAF5, 0x156238: 0x4BFFE0A1, 0x156240: 0x89291E9A,
        0x156248: 0x40820054, 0x156250: 0xABDEC9C6, 0x156258: 0xB3CBC974,
        0x156274: 0x7D5E32AE, 0x15627C: 0x7D5F332E, 0x1562A0: 0xABDE92BA,
        0x1562D4: 0x4BFFF8F5, 0x1562D8: 0x4BFFFC15,
    }, 0x153100, (0x153298, 0x1532C4, 0x153318, 0x15340C,
                  0x1535A4, 0x153120, 0x1539B0, 0x153834))
    require(source[0x13DD8:0x13E04] == target[0x14884:0x148B0],
            "signed subtraction helper changed")
    require(source[0x14E70:0x14EA8] == target[0x13C3C:0x13C74],
            "multiply/shift helper changed")
    print("Selected image hashes, raw instruction words, jump tables and helper bytes match.")
    print("This does not prove execution, complete control flow, units or RAM meaning.")


if __name__ == "__main__":
    main()
