#!/usr/bin/env python3
"""Recheck selected E38 image bytes without modifying either image."""

import argparse
import hashlib
import struct
from pathlib import Path


SOURCE_HASH = "d7bb0384a75ec1a38800e5968833d35edc42e7bdfdcb4e9aa17d6cc9f25e833c"
TARGET_HASH = "6ef498b09329b39361265d42338d5e501655e688bfab3de7de8c032a43da6575"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def word(image, offset):
    return struct.unpack_from(">I", image, offset)[0]


def check_word(image, offset, expected):
    actual = word(image, offset)
    require(actual == expected, f"unexpected instruction at {offset:#x}: {actual:08x}")


def constructed_address(image, lis_offset, addi_offset, register):
    lis = word(image, lis_offset)
    addi = word(image, addi_offset)
    require(lis >> 26 == 15 and (lis >> 21) & 31 == register
            and (lis >> 16) & 31 == 0, f"unexpected lis at {lis_offset:#x}")
    require(addi >> 26 == 14 and (addi >> 21) & 31 == register
            and (addi >> 16) & 31 == register, f"unexpected addi at {addi_offset:#x}")
    low = addi & 0xFFFF
    low = low - 0x10000 if low & 0x8000 else low
    return (((lis & 0xFFFF) << 16) + low) & 0xFFFFFFFF


def branch_target(image, offset):
    instruction = word(image, offset)
    require(instruction >> 26 == 18 and instruction & 1,
            f"expected branch-and-link at {offset:#x}")
    displacement = instruction & 0x03FFFFFC
    if displacement & 0x02000000:
        displacement -= 0x04000000
    return (displacement if instruction & 2 else offset + displacement) & 0xFFFFFFFF


def check_reference(image, lis, addi, reg, header, call, helper):
    actual = constructed_address(image, lis, addi, reg)
    require(actual == header, f"header mismatch: {actual:#x} != {header:#x}")
    require(branch_target(image, call) == helper, f"unexpected lookup call at {call:#x}")


def check_curve(source, target, label, src, dst, count):
    require(source[src - 2:src] == count.to_bytes(2, "big"), f"{label} source header")
    require(target[dst - 2:dst] == count.to_bytes(2, "big"), f"{label} target header")
    values1 = struct.unpack_from(f">{count}H", source, src)
    values2 = struct.unpack_from(f">{count}H", target, dst)
    equal = sum(a == b for a, b in zip(values1, values2))
    print(f"{label}: {src:#x} -> {dst:#x}; equal raw cells {equal}/{count}")


def check_map(source, target, label, src, dst):
    require(source[src - 4:src] == bytes.fromhex("00110011"), f"{label} source header")
    require(target[dst - 4:dst] == bytes.fromhex("00110011"), f"{label} target header")
    values1 = struct.unpack_from(">289H", source, src)
    values2 = struct.unpack_from(">289H", target, dst)
    equal = sum(a == b for a, b in zip(values1, values2))
    print(f"{label}: {src:#x} -> {dst:#x}; equal raw cells {equal}/289")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_12624402", type=Path)
    parser.add_argument("target_12607218", type=Path)
    args = parser.parse_args()
    source = args.source_12624402.read_bytes()
    target = args.target_12607218.read_bytes()
    require(len(source) == len(target) == 2097152, "unexpected image size")
    require(hashlib.sha256(source).hexdigest() == SOURCE_HASH, "source SHA-256 mismatch")
    require(hashlib.sha256(target).hexdigest() == TARGET_HASH, "target SHA-256 mismatch")

    check_reference(source, 0x10A840, 0x10A84C, 12, 0x1E5762, 0x10A858, 0x14A20)
    check_reference(target, 0x0FAAF4, 0x0FAB00, 12, 0x1E513A, 0x0FAB0C, 0x13370)
    check_word(source, 0x10A844, 0x1D6B0024)
    check_word(target, 0x0FAAF8, 0x1D6B0024)
    check_reference(source, 0x108DE4, 0x108DF0, 10, 0x1E50F4, 0x108E00, 0x14AD8)
    check_reference(target, 0x0F9DE8, 0x0F9DF4, 10, 0x1E4C30, 0x0F9E04, 0x134A8)
    check_word(source, 0x108DE8, 0x1D290246)
    check_word(target, 0x0F9DEC, 0x1D290246)

    for src_lis, src_addi, src_header, src_call, dst_lis, dst_addi, dst_header, dst_call in (
        (0x171900, 0x171904, 0x1F9998, 0x17190C, 0x153E7C, 0x153E80, 0x1F9700, 0x153E88),
        (0x17191C, 0x171920, 0x1F9A20, 0x171928, 0x153E98, 0x153E9C, 0x1F9788, 0x153EA4),
        (0x171938, 0x17193C, 0x1F99DC, 0x171944, 0x153EB4, 0x153EB8, 0x1F9744, 0x153EC0),
        (0x171954, 0x171958, 0x1F9A64, 0x171960, 0x153ED0, 0x153ED4, 0x1F97CC, 0x153EDC),
        (0x171840, 0x171844, 0x1F9B28, 0x17184C, 0x153DBC, 0x153DC0, 0x1F9890, 0x153DC8),
    ):
        check_reference(source, src_lis, src_addi, 3, src_header, src_call, 0x14A80)
        check_reference(target, dst_lis, dst_addi, 3, dst_header, dst_call, 0x133D0)
    check_reference(source, 0x171858, 0x17185C, 3, 0x1F9B4C, 0x171864, 0x14A20)
    check_reference(target, 0x153DD4, 0x153DD8, 3, 0x1F98B4, 0x153DE0, 0x13370)
    require(source[0x14A20:0x14A78] == target[0x13370:0x133C8], "unsigned helper differs")
    require(source[0x14A80:0x14AD8] == target[0x133D0:0x13428], "signed helper differs")
    require(source[0x14AD8:0x14B2C] == target[0x134A8:0x134FC], "2D helper prefix differs")
    require(source[0x13DD8:0x13E04] == target[0x14884:0x148B0], "subtract helper differs")
    for image, offsets in (
        (source, {0x171800: 0x2C0C0000, 0x171810: 0x2C1E0000,
                  0x1718E4: 0x2C1E0000, 0x1718F8: 0x2C1E0001,
                  0x171914: 0x2C1E0000, 0x171930: 0x2C1E0001,
                  0x17194C: 0x2C1E0000}),
        (target, {0x153D7C: 0x2C0C0000, 0x153D8C: 0x2C1F0000,
                  0x153E60: 0x2C1E0000, 0x153E74: 0x2C1E0001,
                  0x153E90: 0x2C1E0000, 0x153EAC: 0x2C1E0001,
                  0x153EC8: 0x2C1E0000}),
    ):
        for offset, instruction in offsets.items():
            check_word(image, offset, instruction)
    print("Image hashes, direct address constructions, lookup calls and helper bytes matched.")
    check_curve(source, target, "idle curve A", 0x1E5764, 0x1E513C, 17)
    check_curve(source, target, "idle curve B", 0x1E5788, 0x1E5160, 17)
    check_map(source, target, "idle map A", 0x1E50F8, 0x1E4C34)
    check_map(source, target, "idle map B", 0x1E533E, 0x1E4E7A)
    check_curve(source, target, "nonnegative error, selector 1", 0x1F999A, 0x1F9702, 33)
    check_curve(source, target, "nonnegative error, selector 0", 0x1F9A22, 0x1F978A, 33)
    check_curve(source, target, "negative error, selector 1", 0x1F99DE, 0x1F9746, 33)
    check_curve(source, target, "negative error, selector 0", 0x1F9A66, 0x1F97CE, 33)
    check_curve(source, target, "alternate curve", 0x1F9B2A, 0x1F9892, 17)
    check_curve(source, target, "alternate factor", 0x1F9B4E, 0x1F98B6, 9)
    for name, a, b in (("timer gate", 0x1E55C4, 0x1E50EA),
                       ("input gate", 0x1E55C8, 0x1E50EE),
                       ("other gate", 0x1E559A, 0x1E50DA)):
        print(f"{name}: {int.from_bytes(source[a:a+2], 'big')} / "
              f"{int.from_bytes(target[b:b+2], 'big')} (raw)")
    print("Static observations only; no runtime behavior or physical units established.")


if __name__ == "__main__":
    main()
