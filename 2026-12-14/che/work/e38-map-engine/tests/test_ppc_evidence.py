# SPDX-License-Identifier: GPL-3.0-only
import struct
import hashlib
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


def add(rt, ra, rb):
    return indexed(266, rt, ra, rb)


def bit_or(ra, rs, rb):
    return indexed(444, rs, ra, rb)


class PowerPCEvidenceTest(unittest.TestCase):
    def test_read_write_and_indexed_resolved(self):
        blob = ins(addis(12, 0, 0x40), mem(42, 3, 12, -0x36FA),
                   mem(44, 3, 12, -0x36FA), addi(4, 0, 2),
                   indexed(279, 5, 12, 4))
        result = xrefs(blob, 0, len(blob), [0x3FC906, 0x400002])
        self.assertEqual([(a["access"], a["address"]) for a in result["accesses"]],
                         [("read", 0x3FC906), ("write", 0x3FC906), ("read", 0x400002)])
        self.assertEqual(result["accesses"][-1]["form"], "indexed")
        analyzer = Path(__file__).resolve().parents[1] / "ppc_evidence.py"
        self.assertEqual(result["analyzer_sha256"], hashlib.sha256(analyzer.read_bytes()).hexdigest())

    def test_branch_and_unknown_kill_constants(self):
        blob = ins(addis(12, 0, 0x40), 0x48000004,
                   mem(40, 3, 12, -0x36FA), indexed(279, 3, 12, 4))
        accesses, unknown, _ = scan(blob, 0, len(blob))
        self.assertIsNone(accesses[0]["address"])
        self.assertEqual(unknown, 1)

    def test_overlapping_accesses_are_separate_from_exact_starts(self):
        blob = ins(addis(12, 0, 0x40), mem(36, 3, 12, -0x36FC),
                   mem(40, 4, 12, -0x36FA), mem(38, 5, 12, -0x36F8))
        result = xrefs(blob, 0, len(blob), [0x3FC906, 0x3FC907])
        self.assertEqual([(a["access"], a["address"]) for a in result["accesses"]],
                         [("read", 0x3FC906)])
        self.assertEqual([(a["access"], a["address"], a["matched_addresses"])
                          for a in result["overlapping_access_candidates"]],
                         [("write", 0x3FC904, [0x3FC906, 0x3FC907]),
                          ("read", 0x3FC906, [0x3FC907])])

    def test_overlapping_accesses_wrap_in_32_bit_address_space(self):
        blob = ins(addi(12, 0, -2), mem(32, 3, 12, 0))
        result = xrefs(blob, 0, len(blob), [0, 1])
        self.assertEqual(result["accesses"], [])
        self.assertEqual(result["overlapping_access_candidates"][0]["matched_addresses"], [0, 1])

    def test_constant_register_add_and_copy_resolve_indexed_accesses(self):
        blob = ins(addis(12, 0, 0x40), addi(4, 0, 2), add(5, 4, 4),
                   bit_or(6, 12, 12), indexed(407, 3, 6, 5))
        result = xrefs(blob, 0, len(blob), [0x400004])
        self.assertEqual([(a["access"], a["address"]) for a in result["accesses"]],
                         [("write", 0x400004)])

    def test_unknown_add_operand_invalidates_destination(self):
        blob = ins(addis(12, 0, 0x40), addi(5, 0, 4), add(5, 5, 6),
                   indexed(407, 3, 12, 5))
        result = xrefs(blob, 0, len(blob), [0x400004])
        self.assertEqual(result["accesses"], [])
        self.assertEqual(result["unresolved_indexed_accesses_in_range"], 1)

    def test_load_invalidates_destination(self):
        blob = ins(addis(12, 0, 0x40), mem(40, 12, 12, -0x36FA),
                   mem(44, 3, 12, 0))
        accesses, _, _ = scan(blob, 0, len(blob))
        self.assertEqual(accesses[0]["address"], 0x3FC906)
        self.assertIsNone(accesses[1]["address"])

    def test_integer_update_forms_use_old_base_then_advance_it(self):
        for opcode, kind, width in ((33, "read", 4), (35, "read", 1),
                                    (41, "read", 2), (43, "read", 2),
                                    (37, "write", 4), (39, "write", 1),
                                    (45, "write", 2)):
            with self.subTest(opcode=opcode):
                blob = ins(addi(4, 0, 0x100), mem(opcode, 3, 4, 4),
                           mem(44, 3, 4, 2))
                accesses, _, _ = scan(blob, 0, len(blob))
                self.assertEqual([(a["access"], a["width"], a["address"], a["form"])
                                  for a in accesses],
                                 [(kind, width, 0x104, "displacement_update"),
                                  ("write", 2, 0x106, "displacement")])

    def test_update_store_may_store_base_and_invalid_update_fails_closed(self):
        blob = ins(addi(4, 0, 0x100), mem(45, 4, 4, -2))
        accesses, _, _ = scan(blob, 0, len(blob))
        self.assertEqual(accesses[0]["address"], 0xFE)
        for invalid in (mem(43, 4, 4, 2), mem(43, 3, 0, 2), mem(45, 3, 0, 2)):
            blob = ins(addi(4, 0, 0x100), invalid, mem(44, 3, 4, 0))
            accesses, _, _ = scan(blob, 0, len(blob))
            self.assertEqual(len(accesses), 1)
            self.assertIsNone(accesses[0]["address"])

    def test_update_unknown_base_stays_unknown(self):
        blob = ins(mem(43, 3, 4, 2), mem(44, 3, 4, 0))
        accesses, _, _ = scan(blob, 0, len(blob))
        self.assertEqual([a["address"] for a in accesses], [None, None])

    def test_float_access_widths_and_register_banks(self):
        blob = ins(addis(12, 0, 0x40), mem(48, 12, 12, -0x22F8),
                   0xFC000000,
                   mem(52, 12, 12, -0x22F0), mem(50, 2, 12, -0x22E8),
                   mem(54, 2, 12, -0x22E0))
        result = xrefs(blob, 0, len(blob), [0x3FDD08, 0x3FDD10, 0x3FDD18, 0x3FDD20])
        self.assertEqual([(a["access"], a["width"], a["address"]) for a in result["accesses"]],
                         [("read", 4, 0x3FDD08), ("write", 4, 0x3FDD10),
                          ("read", 8, 0x3FDD18), ("write", 8, 0x3FDD20)])

    def test_constructed_address_is_not_claimed_as_access(self):
        blob = ins(addis(12, 0, 0x40), addi(12, 12, -0x36FA), 0x4E800020)
        result = xrefs(blob, 0, len(blob), [0x3FC906])
        self.assertEqual(len(result["constructed_address_candidates"]), 1)
        self.assertEqual(result["accesses"], [])

    def test_unknown_index_is_reported_as_base_candidate_not_direct_access(self):
        blob = ins(addis(12, 0, 0x40), addi(12, 12, -0x36DC),
                   indexed(343, 3, 12, 4), indexed(407, 3, 12, 4))
        result = xrefs(blob, 0, len(blob), [0x3FC924])
        self.assertEqual(result["accesses"], [])
        self.assertEqual(len(result["unresolved_indexed_base_candidates"]), 2)
        self.assertEqual([x["access"] for x in result["unresolved_indexed_base_candidates"]],
                         ["read", "write"])
        self.assertTrue(all(x["address"] is None for x in result["unresolved_indexed_base_candidates"]))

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
