# SPDX-License-Identifier: GPL-3.0-only
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e38map import MappingError, _reject_image_output
from ppc_evidence import match_sites, scan, xrefs


def ins(*words):
    return b"".join(struct.pack(">I", word) for word in words)


def addis(rt, ra, imm):
    return (15 << 26) | (rt << 21) | (ra << 16) | (imm & 0xFFFF)


def addi(rt, ra, imm):
    return (14 << 26) | (rt << 21) | (ra << 16) | (imm & 0xFFFF)


def mem(op, rt, ra, imm):
    return (op << 26) | (rt << 21) | (ra << 16) | (imm & 0xFFFF)


def indexed(xo, rt, ra, rb):
    return (31 << 26) | (rt << 21) | (ra << 16) | (rb << 11) | (xo << 1)


class PowerPCEvidenceTest(unittest.TestCase):
    def test_read_write_and_indexed_resolved(self):
        blob = ins(addis(12, 0, 0x40), mem(42, 3, 12, -0x36FA),
                   mem(44, 3, 12, -0x36FA), addi(4, 0, 2),
                   indexed(279, 5, 12, 4))
        result = xrefs(blob, 0, len(blob), [0x3FC906, 0x400002])
        self.assertEqual([(a["access"], a["address"]) for a in result["accesses"]],
                         [("read", 0x3FC906), ("write", 0x3FC906), ("read", 0x400002)])
        self.assertEqual(result["accesses"][-1]["form"], "indexed")

    def test_branch_and_unknown_kill_constants(self):
        blob = ins(addis(12, 0, 0x40), 0x48000004,
                   mem(40, 3, 12, -0x36FA), indexed(279, 3, 12, 4))
        accesses, unknown, _ = scan(blob, 0, len(blob))
        self.assertIsNone(accesses[0]["address"])
        self.assertEqual(unknown, 1)

    def test_load_invalidates_destination(self):
        blob = ins(addis(12, 0, 0x40), mem(40, 12, 12, -0x36FA),
                   mem(44, 3, 12, 0))
        accesses, _, _ = scan(blob, 0, len(blob))
        self.assertEqual(accesses[0]["address"], 0x3FC906)
        self.assertIsNone(accesses[1]["address"])

    def test_constructed_address_is_not_claimed_as_access(self):
        blob = ins(addis(12, 0, 0x40), addi(12, 12, -0x36FA), 0x4E800020)
        result = xrefs(blob, 0, len(blob), [0x3FC906])
        self.assertEqual(len(result["constructed_address_candidates"]), 1)
        self.assertEqual(result["accesses"], [])

    def test_code_match_reports_ambiguous_pairs_and_masked_context(self):
        # Both call the same 32-byte helper body at offset 0x40.
        source = ins(addis(3, 0, 0x20), addi(3, 3, -0x100), 0x48000039)
        target = ins(addis(3, 0, 0x20), addi(3, 3, -0x200), 0x48000039)
        source += bytes(0x40 - len(source)) + b"\x60\x00\x00\x00" * 8
        target += bytes(0x40 - len(target)) + b"\x60\x00\x00\x00" * 8
        result = match_sites(source, target, 0, 12, 0x1FFF00, [0x1FFE00])
        self.assertEqual(len(result["matches"]), 1)
        self.assertTrue(result["matches"][0]["same_helper_32"])
        self.assertTrue(result["matches"][0]["same_masked_context"])
        self.assertEqual(result["matches"][0]["status"], "candidate")

    def test_no_assumption_through_intervening_branch(self):
        blob = ins(addis(3, 0, 0x20), addi(3, 3, -0x100),
                   0x48000004, 0x48000031) + bytes(64)
        self.assertFalse(match_sites(blob, blob, 0, 16, 0x1FFF00,
                                     [0x1FFF00])["matches"])

    def test_preceding_branch_is_only_context_not_verification(self):
        source = ins(0x41800010, addis(3, 0, 0x20), addi(3, 3, -0x100),
                     0x48000035) + bytes(64)
        target = ins(0x48000010, addis(3, 0, 0x20), addi(3, 3, -0x200),
                     0x48000035) + bytes(64)
        result = match_sites(source, target, 0, 16, 0x1FFF00, [0x1FFE00])
        self.assertFalse(result["matches"][0]["same_preceding_branch"])
        self.assertEqual(result["matches"][0]["status"], "candidate")

    def test_invalid_bounds_rejected(self):
        with self.assertRaises(ValueError):
            scan(bytes(16), 1, 16)

    def test_refuses_input_image_as_output(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "image.bin"
            path.write_bytes(b"untouched")
            with self.assertRaises(MappingError):
                _reject_image_output(path, [path])
            self.assertEqual(path.read_bytes(), b"untouched")


if __name__ == "__main__":
    unittest.main()
