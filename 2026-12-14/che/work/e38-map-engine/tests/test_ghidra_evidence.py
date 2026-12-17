# SPDX-License-Identifier: GPL-3.0-only
import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ghidra_evidence import branch_evidence, branch_normalized_prefix, compare, load_bundle


def write_rows(path, columns, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def fixture(root, name, opcode):
    directory = root / name
    directory.mkdir()
    image = root / (name + ".bin")
    image.write_bytes(bytes.fromhex(opcode))
    write_rows(directory / "functions.csv",
               ["seed", "entry", "name", "body_min", "body_max", "address_count", "status"],
               [{"seed": "0", "entry": "00000000", "name": name, "body_min": "0",
                 "body_max": "3", "address_count": "4", "status": "candidate"}])
    write_rows(directory / "instructions.csv",
               ["function_entry", "address", "bytes", "mnemonic", "operands"],
               [{"function_entry": "00000000", "address": "00000000", "bytes": opcode,
                 "mnemonic": "blr", "operands": "blr"}])
    write_rows(directory / "references.csv",
               ["function_entry", "instruction", "reference_type", "target"], [])
    return directory, image


class GhidraEvidenceTests(unittest.TestCase):
    def test_comparison_is_candidate_and_hash_bound(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            a, ai = fixture(root, "a", "4e800020")
            b, bi = fixture(root, "b", "4e800020")
            result = compare(a, b, ai, bi)
            self.assertEqual(len(result["matches"]), 1)
            self.assertEqual(result["matches"][0]["mnemonic_sequence_similarity"], 1.0)
            self.assertEqual(result["matches"][0]["status"], "candidate")
            self.assertEqual(len(result["source"]["image_sha256"]), 64)

    def test_rejects_instruction_from_different_image(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            directory, image = fixture(root, "a", "4e800020")
            image.write_bytes(bytes.fromhex("60000000"))
            with self.assertRaisesRegex(ValueError, "instruction/image mismatch"):
                load_bundle(directory, image)

    def test_rejects_reference_without_instruction(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            directory, image = fixture(root, "a", "4e800020")
            write_rows(directory / "references.csv",
                       ["function_entry", "instruction", "reference_type", "target"],
                       [{"function_entry": "0", "instruction": "4",
                         "reference_type": "READ", "target": "100"}])
            with self.assertRaisesRegex(ValueError, "reference lacks"):
                load_bundle(directory, image)

    def test_cfg_edges_are_checked_and_never_promoted(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            a, ai = fixture(root, "a", "41820008")
            b, bi = fixture(root, "b", "41820008")
            columns = ["function_entry", "reference_instruction", "reference_target", "flow_type"]
            edges = [{"function_entry": "0", "reference_instruction": "0",
                      "reference_target": "8", "flow_type": "CONDITIONAL_JUMP"},
                     {"function_entry": "0", "reference_instruction": "0",
                      "reference_target": "4", "flow_type": "FALL_THROUGH"},
                     {"function_entry": "0", "reference_instruction": "0",
                      "reference_target": "8", "flow_type": "COMPUTED_JUMP"}]
            for directory in (a, b):
                write_rows(directory / "cfg-edges.csv", columns, edges)
            result = compare(a, b, ai, bi)
            self.assertEqual(result["matches"][0]["cfg_direct_edge_profile_similarity"], 1.0)
            self.assertEqual(result["matches"][0]["status"], "candidate")
            self.assertEqual(result["source"]["functions"][0]["cfg_unverified_edges"], 1)
            self.assertIn("cfg-edges.csv", result["source"]["evidence_sha256"])

    def test_rejects_mismatched_cfg_target(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            directory, image = fixture(root, "a", "41820008")
            write_rows(directory / "cfg-edges.csv",
                       ["function_entry", "reference_instruction", "reference_target", "flow_type"],
                       [{"function_entry": "0", "reference_instruction": "0",
                         "reference_target": "c", "flow_type": "CONDITIONAL_JUMP"}])
            with self.assertRaisesRegex(ValueError, "CFG edge target mismatch"):
                load_bundle(directory, image)

    def test_instruction_word_call_and_branch_evidence(self):
        image = bytearray(160)
        image[64:96] = b"\x60\x00\x00\x00" * 8
        image[96:128] = image[64:96]
        # bl from 0 to 64 and back-branch from 8 to 0.
        calls, branches = branch_evidence(
            [(0, bytes.fromhex("48000041")), (4, bytes.fromhex("60000000")),
             (8, bytes.fromhex("4082fff8"))], bytes(image))
        self.assertEqual(calls[0]["target"], 64)
        self.assertEqual(len(calls[0]["target_prefix_sha256"]), 64)
        self.assertEqual(branches[0]["target"], 0)
        self.assertEqual(branches[0]["scope"], "local")
        self.assertEqual(branches[0]["direction"], "backward")
        relocated, _ = branch_evidence([(32, bytes.fromhex("48000041"))], bytes(image))
        self.assertEqual(relocated[0]["target"], 96)
        self.assertEqual(calls[0]["target_prefix_sha256"], relocated[0]["target_prefix_sha256"])

    def test_unknown_evidence_is_not_a_perfect_match(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            a, ai = fixture(root, "a", "4e800020")
            b, bi = fixture(root, "b", "4e800020")
            pair = compare(a, b, ai, bi)["matches"][0]
            self.assertIsNone(pair["callee_prefix_sequence_similarity"])
            self.assertIsNone(pair["callee_branch_normalized_prefix_sequence_similarity"])
            self.assertIsNone(pair["conditional_branch_shape_similarity"])
            self.assertIsNone(pair["cfg_direct_edge_profile_similarity"])
            self.assertIsNone(pair["source_cfg_direct_edge_count"])
            self.assertEqual(pair["status"], "candidate")

    def test_normalized_prefix_masks_displacement_not_branch_condition_or_link(self):
        a = bytes.fromhex("480000414082000860000000")
        relocated = bytes.fromhex("480001014082004060000000")
        different_condition = bytes.fromhex("480001014182004060000000")
        different_link = bytes.fromhex("480001004082004060000000")
        self.assertEqual(branch_normalized_prefix(a), branch_normalized_prefix(relocated))
        self.assertNotEqual(branch_normalized_prefix(a), branch_normalized_prefix(different_condition))
        self.assertNotEqual(branch_normalized_prefix(a), branch_normalized_prefix(different_link))

    def test_comparison_reports_normalized_call_prefix_separately(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            a, ai = fixture(root, "a", "48000041")
            b, bi = fixture(root, "b", "48000041")
            ai.write_bytes(bytes.fromhex("48000041") + bytes(60) +
                           bytes.fromhex("48000041") + bytes(28))
            bi.write_bytes(bytes.fromhex("48000041") + bytes(60) +
                           bytes.fromhex("48000101") + bytes(28))
            pair = compare(a, b, ai, bi)["matches"][0]
            self.assertEqual(pair["callee_prefix_sequence_similarity"], 0.0)
            self.assertEqual(pair["callee_branch_normalized_prefix_sequence_similarity"], 1.0)
            self.assertEqual(pair["status"], "candidate")

    def test_absolute_out_of_image_call_has_no_prefix(self):
        calls, _ = branch_evidence([(0, bytes.fromhex("4bffffff"))], b"\0" * 64)
        self.assertEqual(calls[0]["target"], 0xFFFFFFFC)
        self.assertIsNone(calls[0]["target_prefix_sha256"])


if __name__ == "__main__":
    unittest.main()
