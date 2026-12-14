#!/usr/bin/env python3
"""Verify bounded cross-image spark references against known input hashes."""

import argparse
import hashlib
import importlib.util
import struct
import sys
from pathlib import Path


sys.dont_write_bytecode = True
prior_path = Path(__file__).with_name("E38-Idle-Cross-OS-Trace-Check.py")
spec = importlib.util.spec_from_file_location("e38_trace_check", prior_path)
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)


def conditional_target(image, offset):
    instruction = prior.word(image, offset)
    prior.require(instruction >> 26 == 16, f"expected conditional branch at {offset:#x}")
    displacement = instruction & 0xFFFC
    if displacement & 0x8000:
        displacement -= 0x10000
    return (displacement if instruction & 2 else offset + displacement) & 0xFFFFFFFF


def compare_data(source, target, label, src, dst, count, width, expected_equal):
    left = source[src:src + count * width]
    right = target[dst:dst + count * width]
    prior.require(len(left) == len(right) == count * width, f"{label} out of range")
    equal = sum(left[i:i + width] == right[i:i + width]
                for i in range(0, len(left), width))
    prior.require(equal == expected_equal, f"{label} equality changed: {equal}")
    print(f"{label}: {src:#x} -> {dst:#x}: {equal}/{count} matching raw cells")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_12624402", type=Path)
    parser.add_argument("target_12607218", type=Path)
    args = parser.parse_args()
    source = args.source_12624402.read_bytes()
    target = args.target_12607218.read_bytes()
    for data, digest, name in ((source, prior.SOURCE_HASH, "source"),
                               (target, prior.TARGET_HASH, "target")):
        prior.require(len(data) == 2097152, f"{name} size mismatch")
        prior.require(hashlib.sha256(data).hexdigest() == digest, f"{name} SHA-256 mismatch")

    for image, lis, addi, header, call, helper in (
        (source, 0x17365C, 0x173664, 0x1F9554, 0x17366C, 0x14D50),
        (target, 0x156218, 0x156220, 0x1F92BC, 0x156228, 0x13720),
        (source, 0x173388, 0x17338C, 0x1FA04C, 0x173394, 0x14A80),
        (target, 0x155470, 0x155474, 0x1F9DB4, 0x15547C, 0x133D0),
        (source, 0x17339C, 0x1733A0, 0x1FA008, 0x1733A8, 0x14A80),
        (target, 0x155484, 0x155488, 0x1F9D70, 0x155490, 0x133D0),
        (source, 0x172644, 0x172648, 0x1F9B04, 0x172654, 0x14A80),
        (target, 0x15449C, 0x1544A0, 0x1F986C, 0x1544AC, 0x133D0),
    ):
        prior.check_reference(image, lis, addi, 3, header, call, helper)

    for image, branch, expected in (
        (source, 0x1735A0, 0x17363C), (source, 0x1735A8, 0x1737E0),
        (target, 0x156164, 0x1561F8), (target, 0x15616C, 0x156384),
        (source, 0x173384, 0x17339C), (target, 0x15546C, 0x155484),
    ):
        prior.require(conditional_target(image, branch) == expected, f"branch mismatch at {branch:#x}")
    for image, branch, expected in (
        (source, 0x1737E0, 0x1732C4), (target, 0x156384, 0x1553C4),
        (source, 0x173370, 0x10980), (target, 0x155458, 0x10980),
    ):
        prior.require(prior.branch_target(image, branch) == expected, f"call mismatch at {branch:#x}")
    for image, offset, expected in (
        (source, 0x17359C, 0x2C0B0002), (source, 0x1735A4, 0x2C0B0003),
        (target, 0x156160, 0x2C0B0002), (target, 0x156168, 0x2C0B0003),
        (source, 0x173374, 0x2C1F0000), (target, 0x15545C, 0x2C1D0000),
        (source, 0x172594, 0x3F200020), (source, 0x172598, 0xAB399BC2),
        (target, 0x1543E8, 0x3F000020), (target, 0x1543EC, 0xAB18992A),
    ):
        prior.check_word(image, offset, expected)

    prior.require(source[0x1F9554:0x1F9557] == target[0x1F92BC:0x1F92BF]
                  == bytes.fromhex("212102"), "base map header mismatch")
    for image, address in ((source, 0x1FA04C), (target, 0x1F9DB4),
                           (source, 0x1FA008), (target, 0x1F9D70),
                           (source, 0x1F6C70), (target, 0x1F6A1C)):
        prior.require(image[address:address + 2] == b"\x00\x21", f"header mismatch at {address:#x}")
    for image, address in ((source, 0x1F9B04), (target, 0x1F986C)):
        prior.require(image[address:address + 2] == b"\x00\x11", f"floor header mismatch at {address:#x}")
    prior.require(source[0x14D50:0x14E18] == target[0x13720:0x137E8], "byte-map helpers differ")
    prior.require(source[0x10980:0x109BC] == target[0x10980:0x109BC], "shift helpers differ")
    prior.require(source[0x149B0:0x149D8] == target[0x10AC0:0x10AE8], "add helpers differ")
    compare_data(source, target, "base map", 0x1F9557, 0x1F92BF, 1089, 1, 946)
    compare_data(source, target, "coast nonnegative", 0x1FA04E, 0x1F9DB6, 33, 2, 1)
    compare_data(source, target, "coast negative", 0x1FA00A, 0x1F9D72, 33, 2, 31)
    compare_data(source, target, "floor", 0x1F9B06, 0x1F986E, 17, 2, 14)
    compare_data(source, target, "speed-like axis", 0x1F6C72, 0x1F6A1E, 33, 2, 33)
    prior.require(struct.unpack_from(">h", source, 0x1F9BC2)[0] == 1280
                  and struct.unpack_from(">h", target, 0x1F992A)[0] == 1280,
                  "coefficient value mismatch")
    print("Selected branch, pointer, helper and image checks passed; this is not runtime validation.")


if __name__ == "__main__":
    main()
