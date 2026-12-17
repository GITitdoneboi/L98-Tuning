import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ppc_cfg_flow as flow


def d(op, rt, ra, imm):
    return op << 26 | rt << 21 | ra << 16 | (imm & 0xFFFF)


def branch(pc, target, link=False):
    return 18 << 26 | ((target - pc) & 0x03FFFFFC) | int(link)


def conditional(pc, target):
    return 16 << 26 | 12 << 21 | ((target - pc) & 0xFFFC)


class CfgFlowTests(unittest.TestCase):
    def test_second_pointer_store_requires_proven_callee_preservation(self):
        caller = {0: d(15, 31, 0, 0x40), 4: d(14, 31, 31, -0x2456),
                  8: d(44, 3, 31, 0), 12: branch(12, 0x40, True),
                  16: d(44, 3, 31, 0), 20: 0x4E800020}
        helper = {0x40: d(14, 3, 3, 1), 0x44: 0x4E800020}
        for functions, expected in (({0: caller, 0x40: helper}, 0x3FDBAA),
                                    ({0: caller}, None)):
            accesses = flow.run(functions, [0])["memory_accesses"]
            self.assertEqual([(a["pc"], a["address"]) for a in accesses],
                             [(8, 0x3FDBAA), (16, expected)])

    def test_sign_extension_propagates_values_and_callee_return(self):
        for xo, value, expected in ((954, 0x7F, 0x7F), (954, 0x80, 0xFFFFFF80),
                                    (922, 0x7FFF, 0x7FFF), (922, 0x8000, 0xFFFF8000)):
            for record in (0, 1):
                ext = 31 << 26 | 4 << 21 | 3 << 16 | xo << 1 | record
                funcs = {
                    0: {0: d(14, 4, 0, value), 4: branch(4, 0x40, True),
                        8: d(36, 3, 0, 0x100), 12: 0x4E800020},
                    0x40: {0x40: ext, 0x44: 0x4E800020},
                }
                result = flow.run(funcs, [0])
                caller_store = next(x for x in result["memory_accesses"] if x["function"] == 0)
                self.assertEqual(caller_store["stored_value"], expected)
                self.assertEqual(flow.register_clobbers(funcs, 0x40)[0], frozenset((3,)))
                self.assertEqual(flow.constant_return(funcs, 0x40, [None] * 4 + [value] + [None] * 27, {}),
                                 expected)

    def test_sign_extension_unknown_and_reserved_field_fail_closed(self):
        for xo in (922, 954):
            ext = 31 << 26 | 4 << 21 | 3 << 16 | xo << 1
            funcs = {0: {0: ext, 4: d(36, 3, 0, 0x100), 8: 0x4E800020}}
            self.assertIsNone(flow.run(funcs, [0])["memory_accesses"][0]["stored_value"])
            funcs[0][0] = ext | 1 << 11
            self.assertIsNone(flow.register_clobbers(funcs, 0))
            self.assertIsNone(flow.constant_return(funcs, 0, [0] * 32, {}))
            self.assertIsNone(flow.run(funcs, [0])["memory_accesses"][0]["stored_value"])

    def test_sign_extension_source_destination_overlap(self):
        for xo, value, expected in ((954, 0x80, 0xFFFFFF80), (922, 0x8000, 0xFFFF8000)):
            ext = 31 << 26 | 3 << 21 | 3 << 16 | xo << 1
            funcs = {0: {0: d(14, 3, 0, value), 4: ext, 8: d(36, 3, 0, 0x100), 12: 0x4E800020}}
            self.assertEqual(flow.run(funcs, [0])["memory_accesses"][0]["stored_value"], expected)

    def test_small_update_stores_truncate_and_advance_base(self):
        words = {0: d(14, 4, 0, 0x100), 4: d(14, 3, 0, -2),
                 8: d(39, 3, 4, 1), 12: d(45, 3, 4, 2),
                 16: d(39, 4, 4, -1), 20: 0x4E800020}
        accesses = flow.run({0: words}, [0])["memory_accesses"]
        self.assertEqual([(x["address"], x["width"], x["stored_value"]) for x in accesses],
                         [(0x101, 1, 0xFE), (0x103, 2, 0xFFFE), (0x102, 1, 0x03)])
        self.assertEqual(flow.register_clobbers({0: words}, 0)[0], frozenset((3, 4)))
        for opcode in (39, 45):
            invalid = {0: d(opcode, 3, 0, 1), 4: 0x4E800020}
            result = flow.run({0: invalid}, [0])
            self.assertEqual(result["memory_accesses"], [])
            self.assertIn({"function": 0, "address": 0}, result["unresolved_edges"])
            self.assertIsNone(flow.register_clobbers({0: invalid}, 0))

    def test_small_update_store_invalidates_overlapping_stack_spill(self):
        words = {0: d(14, 3, 0, 0x55), 4: d(36, 3, 1, 4),
                 8: d(39, 3, 1, 5), 12: d(32, 4, 1, -1),
                 16: d(38, 4, 0, 0x20), 20: 0x4E800020}
        accesses = flow.run({0: words}, [0])["memory_accesses"]
        self.assertEqual(accesses[1]["stack_offset"], 5)
        self.assertIsNone(accesses[-1]["stored_value"])

    def test_update_store_callee_clobbers_base_but_preserves_constant_return(self):
        funcs = {
            0: {0: d(14, 4, 0, 0x100), 4: branch(4, 0x40, True),
                8: d(38, 3, 4, 0), 12: 0x4E800020},
            0x40: {0x40: d(14, 3, 0, 0x55), 0x44: d(39, 3, 4, 1),
                   0x48: 0x4E800020},
        }
        result = flow.run(funcs, [0])
        caller_store = next(x for x in result["memory_accesses"] if x["function"] == 0)
        self.assertIsNone(caller_store["address"])
        self.assertEqual(caller_store["stored_value"], 0x55)
        self.assertEqual(result["direct_calls"][0]["modeled_possible_gpr_writes"], [3, 4])

    def test_lwzu_advances_base_and_invalid_forms_stop(self):
        words = {0: d(14, 4, 0, 0x100), 4: d(33, 3, 4, 4),
                 8: d(36, 3, 4, 0), 12: 0x4E800020}
        accesses = flow.run({0: words}, [0])["memory_accesses"]
        self.assertEqual([(x["address"], x["form"]) for x in accesses],
                         [(0x104, "displacement_update"), (0x104, "displacement")])
        self.assertIsNone(accesses[1]["stored_value"])
        self.assertEqual(flow.register_clobbers({0: words}, 0)[0], frozenset((3, 4)))
        for invalid in (d(33, 3, 0, 4), d(33, 4, 4, 4)):
            words[4] = invalid
            result = flow.run({0: words}, [0])
            self.assertEqual(result["memory_accesses"], [])
            self.assertIn({"function": 0, "address": 4}, result["unresolved_edges"])
            self.assertIsNone(flow.register_clobbers({0: words}, 0))

    def test_lwzu_recovers_exact_stack_spill(self):
        words = {0: d(14, 3, 0, 0x55), 4: d(36, 3, 1, 4),
                 8: d(33, 4, 1, 4), 12: d(38, 4, 0, 0x20), 16: 0x4E800020}
        accesses = flow.run({0: words}, [0])["memory_accesses"]
        self.assertEqual(accesses[-1]["stored_value"], 0x55)

    def test_lbzu_updates_base_and_forgets_untracked_byte(self):
        words = {0: d(14, 4, 0, 0x100), 4: d(14, 3, 0, 0x55),
                 8: d(35, 3, 4, -1), 12: d(38, 3, 4, 0), 16: 0x4E800020}
        accesses = flow.run({0: words}, [0])["memory_accesses"]
        self.assertEqual([(x["address"], x["width"]) for x in accesses], [(0xFF, 1), (0xFF, 1)])
        self.assertIsNone(accesses[-1]["stored_value"])
        self.assertEqual(flow.register_clobbers({0: words}, 0)[0], frozenset((3, 4)))
        for invalid in (d(35, 3, 0, 1), d(35, 4, 4, 1)):
            words[8] = invalid
            result = flow.run({0: words}, [0])
            self.assertEqual(result["memory_accesses"], [])
            self.assertIn({"function": 0, "address": 8}, result["unresolved_edges"])
            self.assertIsNone(flow.register_clobbers({0: words}, 0))

    def test_halfword_update_loads_advance_base_and_forget_loaded_value(self):
        for opcode in (41, 43):
            words = {0: d(14, 4, 0, 0x100), 4: d(14, 3, 0, 0x55),
                     8: d(opcode, 3, 4, -2), 12: d(44, 3, 4, 0), 16: 0x4E800020}
            result = flow.run({0: words}, [0])
            self.assertEqual([(x["address"], x["width"]) for x in result["memory_accesses"]],
                             [(0xFE, 2), (0xFE, 2)])
            self.assertIsNone(result["memory_accesses"][-1]["stored_value"])
            self.assertEqual(flow.register_clobbers({0: words}, 0)[0], frozenset((3, 4)))
            for invalid in (d(opcode, 3, 0, 2), d(opcode, 4, 4, 2)):
                words[8] = invalid
                result = flow.run({0: words}, [0])
                self.assertEqual(result["memory_accesses"], [])
                self.assertIn({"function": 0, "address": 8}, result["unresolved_edges"])
                self.assertIsNone(flow.register_clobbers({0: words}, 0))
                self.assertIsNone(flow.constant_return({0: words}, 0, [0] * 32, {}))

    def test_halfword_update_load_callee_clobbers_base_and_preserves_return(self):
        for opcode in (41, 43):
            funcs = {
                0: {0: d(14, 4, 0, 0x100), 4: branch(4, 0x40, True),
                    8: d(38, 3, 4, 0), 12: 0x4E800020},
                0x40: {0x40: d(14, 3, 0, 0x55), 0x44: d(opcode, 5, 4, 2),
                       0x48: 0x4E800020},
            }
            result = flow.run(funcs, [0])
            caller_store = next(x for x in result["memory_accesses"] if x["function"] == 0)
            self.assertIsNone(caller_store["address"])
            self.assertEqual(caller_store["stored_value"], 0x55)
            self.assertEqual(result["direct_calls"][0]["modeled_possible_gpr_writes"], [3, 4, 5])

    def test_image_jump_table_requires_pattern_export_and_explicit_opt_in(self):
        branch_pc, table = 0x38, 0x3C
        words = {
            0x20: 0x280B0006, 0x24: 0x556B103A, 0x28: 0x3D8B0000,
            0x2C: 0x41810020, 0x30: 0x816C003C,
            0x34: 0x7D6903A6, branch_pc: 0x4E800420,
        }
        targets = [0x70 + 4 * i for i in range(7)]
        for pc in targets:
            words[pc] = 0x4E800020
        image = bytearray(0x100)
        for pc, word in words.items():
            image[pc:pc + 4] = word.to_bytes(4, "big")
        for index, target in enumerate(targets):
            image[table + 4 * index:table + 4 * index + 4] = target.to_bytes(4, "big")
        edges = [{"function_entry": "20", "reference_instruction": "38",
                  "reference_target": f"{target:x}", "target_in_function": "true",
                  "flow_type": "COMPUTED_JUMP"} for target in targets]
        tables = flow.image_jump_table_candidates(image, {0x20: words}, edges)
        self.assertEqual(tables[(0x20, branch_pc)]["targets"], targets)
        self.assertEqual(flow.run({0x20: words}, [0x20])["image_backed_jump_tables_used"], [])
        self.assertEqual(len(flow.run({0x20: words}, [0x20], image_jump_tables=tables)
                             ["image_backed_jump_tables_used"]), 1)
        self.assertEqual(flow.image_jump_table_candidates(image, {0x20: words}, edges[:-1]), {})
        image[table + 3] ^= 4
        self.assertEqual(flow.image_jump_table_candidates(image, {0x20: words}, edges), {})

    def test_constant_local_ctr_jump_does_not_invent_fallthrough(self):
        words = {0: d(14, 3, 0, 16), 4: 0x7C6903A6, 8: 0x4E800420,
                 12: d(38, 4, 0, 0x11), 16: d(14, 3, 0, 0x55),
                 20: d(38, 3, 0, 0x12), 24: 0x4E800020}
        result = flow.run({0: words}, [0])
        self.assertEqual(result["known_intra_function_indirect_jumps"][0]["target"], 16)
        self.assertEqual([x["pc"] for x in result["memory_accesses"]], [20])
        words[0] = d(32, 3, 0, 0)
        result = flow.run({0: words}, [0])
        self.assertEqual(result["known_intra_function_indirect_jumps"], [])
        self.assertFalse(any(x["pc"] == 20 for x in result["memory_accesses"]))

    def test_constant_lr_and_ctr_calls_follow_only_known_targets(self):
        for move, call in ((0x7C6803A6, 0x4E800021), (0x7C6903A6, 0x4E800421)):
            funcs = {
                0: {0: d(14, 3, 0, 0x100), 4: move, 8: call,
                    12: d(38, 3, 0, 0x10), 16: 0x4E800020},
                0x100: {0x100: d(14, 3, 0, 0x55), 0x104: 0x4E800020},
            }
            result = flow.run(funcs, [0])
            self.assertEqual(result["known_indirect_calls"][0]["target"], 0x100)
            self.assertEqual(result["memory_accesses"][0]["stored_value"], 0x55)
            funcs[0][0] = d(32, 3, 0, 0)
            result = flow.run(funcs, [0])
            self.assertEqual(result["known_indirect_calls"], [])
            self.assertFalse(any(item["pc"] == 12 for item in result["memory_accesses"]))
            self.assertIn({"function": 0, "address": 8}, result["unresolved_edges"])

    def test_unknown_indirect_return_is_opt_in_and_clobbers_state(self):
        words = {0: d(14, 4, 0, 0x55), 4: 0x4E800021,
                 8: d(38, 4, 0, 0x10), 12: 0x4E800020}
        self.assertEqual(flow.run({0: words}, [0])["memory_accesses"], [])
        result = flow.run({0: words}, [0], allow_unknown_indirect_returns=True)
        self.assertEqual(result["assumed_unknown_indirect_returns"], [{"function": 0, "pc": 4}])
        self.assertIsNone(result["memory_accesses"][0]["stored_value"])
        self.assertEqual(result["memory_accesses"][0]["address"], 0x10)

    def test_cross_function_direct_jump_requires_unique_owner_and_opt_in(self):
        source = {0: d(14, 3, 0, 7), 4: 0x48000010}
        destination = {16: 0x4E800020, 20: d(38, 3, 0, 0x10), 24: 0x4E800020}
        functions = {0: source, 16: destination}
        self.assertEqual(flow.run(functions, [0])["memory_accesses"], [])
        result = flow.run(functions, [0], allow_cross_function_direct_jumps=True)
        self.assertEqual(result["memory_accesses"][0]["stored_value"], 7)
        self.assertEqual(result["cross_function_direct_jumps"],
                         [{"function": 0, "pc": 4, "target_owner": 16, "target": 20}])
        functions[32] = {20: destination[20], 32: 0x4E800020}
        ambiguous = flow.run(functions, [0], allow_cross_function_direct_jumps=True)
        self.assertEqual(ambiguous["memory_accesses"], [])
        self.assertEqual(ambiguous["cross_function_direct_jumps"], [])

    def test_stack_spill_reload_and_overlapping_store(self):
        self.assertEqual(flow.add_base_hint(("stack", 0), 0xFFFFFFFF), ("stack", -1))
        self.assertIsNone(flow.add_base_hint(("stack", 0), 0x40000000))
        words = {0: d(37, 1, 1, -32), 4: d(15, 3, 0, 0x40),
                 8: d(36, 3, 1, 8), 12: d(14, 3, 0, 0),
                 16: d(32, 3, 1, 8), 20: d(44, 4, 3, 0x10),
                 24: 0x4E800020}
        accesses = {x["pc"]: x for x in flow.run({0: words}, [0])["memory_accesses"]}
        self.assertEqual(accesses[0]["stack_offset"], -32)
        self.assertEqual(accesses[8]["stack_offset"], -24)
        self.assertEqual(accesses[20]["address"], 0x400010)
        words[12] = d(38, 4, 1, 9)
        self.assertIsNone(next(x for x in flow.run({0: words}, [0])["memory_accesses"]
                               if x["pc"] == 20)["address"])
        words[12] = d(36, 4, 5, 0)
        self.assertIsNone(next(x for x in flow.run({0: words}, [0])["memory_accesses"]
                               if x["pc"] == 20)["address"])

    def test_stack_spill_join_and_call_fail_closed(self):
        words = {0: d(15, 3, 0, 0x40), 4: d(36, 3, 1, 8),
                 8: conditional(8, 20), 12: d(36, 4, 1, 8),
                 16: branch(16, 20), 20: d(32, 3, 1, 8),
                 24: d(44, 4, 3, 0), 28: 0x4E800020}
        self.assertIsNone(next(x for x in flow.run({0: words}, [0])["memory_accesses"]
                               if x["pc"] == 24)["address"])
        words[8] = branch(8, 0x100, True)
        self.assertIsNone(next(x for x in flow.run({0: words, 0x100: {0x100: 0x4E800020}}, [0])
                               ["memory_accesses"] if x["pc"] == 24)["address"])
        invalid = {0: d(37, 3, 0, 4), 4: d(36, 3, 0, 0)}
        self.assertEqual(flow.run({0: invalid}, [0])["memory_accesses"], [])

    def test_rotate_mask_and_insert_preserve_unknowns(self):
        insert = 0x51603672
        self.assertEqual(flow.rotate_mask(insert, 1, 0x1234, 6), 0x1274)
        self.assertIsNone(flow.rotate_mask(insert, 1, None, 6))
        wrap = 21 << 26 | 28 << 6 | 3 << 1
        self.assertEqual(flow.rotate_mask(wrap, 0xFFFFFFFF, None, 0), 0xF000000F)
        self.assertIsNone(flow.rotate_mask(wrap, None, None, 0))
        words = {0: d(14, 11, 0, 1), 4: d(14, 0, 0, 0), 8: insert,
                 12: d(38, 0, 0, 0), 16: 0x4E800020}
        self.assertEqual(flow.run({0: words}, [0])["memory_accesses"][0]["stored_value"], 0x40)

    def test_stored_constants_are_width_limited_and_conflicts_are_unknown(self):
        words = {0: d(15, 3, 0, 0x40), 4: d(14, 4, 0, -1),
                 8: d(38, 4, 3, 0), 12: d(44, 4, 3, 2),
                 16: conditional(16, 28), 20: d(14, 4, 0, 2),
                 24: branch(24, 32), 28: d(14, 4, 0, 1),
                 32: d(38, 4, 3, 1), 36: 0x4E800020}
        accesses = {x["pc"]: x for x in flow.run({0: words}, [0])["memory_accesses"]}
        self.assertEqual(accesses[8]["stored_value"], 0xff)
        self.assertEqual(accesses[12]["stored_value"], 0xffff)
        self.assertIsNone(accesses[32]["stored_value"])

    def test_equal_branches_preserve_constant_and_conflicts_lose_it(self):
        words = {
            0: d(15, 3, 0, 0x40),
            4: conditional(4, 16),
            8: d(14, 3, 3, 0x10),
            12: branch(12, 20),
            16: d(14, 3, 3, 0x10),
            20: d(44, 4, 3, 0),
            24: 0x4E800020,
        }
        result = flow.run({0: words}, [0])
        self.assertEqual(result["memory_accesses"][0]["address"], 0x400010)
        words[16] = d(14, 3, 3, 0x12)
        result = flow.run({0: words}, [0])
        self.assertIsNone(result["memory_accesses"][0]["address"])

    def test_direct_call_propagates_inputs_and_preserves_proven_registers(self):
        funcs = {
            0: {0: d(15, 3, 0, 0x40), 4: branch(4, 0x100, True),
                8: d(44, 4, 3, 0), 12: 0x4E800020},
            0x100: {0x100: d(44, 4, 3, 0x12), 0x104: 0x4E800020},
        }
        result = flow.run(funcs, [0])
        accesses = {(x["function"], x["pc"]): x for x in result["memory_accesses"]}
        self.assertEqual(accesses[(0x100, 0x100)]["address"], 0x400012)
        self.assertEqual(accesses[(0, 8)]["address"], 0x400000)
        summary = next(x for x in result["call_summaries"] if x["function"] == 0)
        self.assertEqual(summary["known_transitive_functions"], [0, 0x100])
        self.assertEqual(summary["observed_transitive_memory_operations"], 2)

    def test_constant_returns_propagate_only_when_all_paths_agree(self):
        funcs = {
            0: {0: d(15, 3, 0, 0x40), 4: branch(4, 0x100, True),
                8: d(38, 4, 3, 0), 12: 0x4E800020},
            0x100: {0x100: conditional(0x100, 0x110),
                    0x104: d(14, 3, 3, 0x20),
                    0x108: branch(0x108, 0x114),
                    0x110: d(14, 3, 3, 0x20),
                    0x114: 0x4E800020},
        }
        access = flow.run(funcs, [0])["memory_accesses"][0]
        self.assertEqual(access["address"], 0x400020)
        funcs[0x100][0x110] = d(14, 3, 3, 0x24)
        self.assertIsNone(flow.run(funcs, [0])["memory_accesses"][0]["address"])
        funcs[0x100][0x110] = 0
        self.assertIsNone(flow.run(funcs, [0])["memory_accesses"][0]["address"])

    def test_unrecognized_callee_and_recursion_discard_caller_registers(self):
        funcs = {
            0: {0: d(15, 3, 0, 0x40), 4: branch(4, 0x100, True),
                8: d(44, 4, 3, 0), 12: 0x4E800020},
            0x100: {0x100: 0, 0x104: 0x4E800020},
        }
        accesses = {(x["function"], x["pc"]): x for x in flow.run(funcs, [0])["memory_accesses"]}
        self.assertIsNone(accesses[(0, 8)]["address"])
        funcs[0x100] = {0x100: branch(0x100, 0x100, True), 0x104: 0x4E800020}
        self.assertIsNone(flow.register_clobbers(funcs, 0x100))

    def test_clobbers_union_all_conditional_paths(self):
        words = {0: conditional(0, 12), 4: d(14, 3, 0, 1),
                 8: branch(8, 16), 12: d(14, 4, 0, 1), 16: 0x4E800020}
        self.assertEqual(flow.register_clobbers({0: words}, 0),
                         (frozenset((3, 4)), frozenset()))

    def test_float_clobber_summary_follows_nested_direct_call(self):
        funcs = {
            0: {0: branch(0, 0x100, True), 4: 0x4E800020},
            0x100: {0x100: d(48, 1, 3, 0), 0x104: 0x4E800020},
        }
        self.assertEqual(flow.register_clobbers(funcs, 0),
                         (frozenset(), frozenset((1,))))
        funcs[0x100][0x100] = 0x4E800420
        self.assertIsNone(flow.register_clobbers(funcs, 0))

    def test_float_memory_origins_through_add_and_clobber(self):
        fadd = 63 << 26 | 3 << 21 | 1 << 16 | 2 << 11 | 21 << 1
        words = {
            0: d(15, 3, 0, 0x40),
            4: d(48, 1, 3, 0x100),
            8: d(48, 2, 3, 0x104),
            12: fadd,
            16: d(52, 3, 3, 0x108),
            20: 0,
            24: d(52, 3, 3, 0x10C),
            28: 0x4E800020,
        }
        result = {x["pc"]: x for x in flow.run({0: words}, [0])["memory_accesses"]}
        self.assertEqual(result[16]["float_origins"], [0x400100, 0x400104])
        self.assertEqual(result[16]["address"], 0x400108)
        self.assertIsNone(result[24]["address"])
        self.assertIsNone(result[24]["float_origins"])

    def test_loop_terminates_and_iteration_budget_fails_closed(self):
        words = {0: d(14, 3, 0, 0), 4: d(14, 3, 3, 1),
                 8: conditional(8, 4), 12: d(44, 4, 3, 0), 16: 0x4E800020}
        result = flow.run({0: words}, [0])
        self.assertIsNone(result["memory_accesses"][0]["address"])
        with self.assertRaisesRegex(ValueError, "iteration limit"):
            flow.run({0: words}, [0], max_updates=1)

    def test_computed_branch_does_not_invent_fallthrough(self):
        words = {0: 0x4E800020, 4: d(44, 4, 0, 0x10)}
        result = flow.run({0: words}, [0])
        self.assertEqual(result["memory_accesses"], [])
        self.assertEqual(result["unresolved_edges"], [{"function": 0, "address": 0}])

    def test_indexed_float_origins_and_unknown_index(self):
        lfsx = 31 << 26 | 1 << 21 | 3 << 16 | 4 << 11 | 535 << 1
        stfsx = 31 << 26 | 1 << 21 | 3 << 16 | 4 << 11 | 663 << 1
        words = {0: d(15, 3, 0, 0x40), 4: d(14, 4, 0, 0x20),
                 8: lfsx, 12: stfsx, 16: d(32, 4, 3, 0),
                 20: stfsx, 24: 0x4E800020}
        result = {x["pc"]: x for x in flow.run({0: words}, [0])["memory_accesses"]}
        self.assertEqual(result[8]["address"], 0x400020)
        self.assertEqual(result[12]["float_origins"], [0x400020])
        self.assertEqual(result[12]["form"], "indexed")
        self.assertIsNone(result[20]["address"])
        self.assertEqual(result[20]["base_value"], 0x400000)
        self.assertIsNone(result[20]["index_value"])

    def test_additive_alias_hint_is_not_a_resolved_address(self):
        add = 31 << 26 | 28 << 21 | 10 << 16 | 11 << 11 | 266 << 1
        words = {0: d(15, 10, 0, 0x40), 4: d(14, 10, 10, -17220),
                 8: add, 12: d(42, 3, 28, 20), 16: 0x4E800020}
        result = flow.run({0: words}, [0])["memory_accesses"][0]
        self.assertIsNone(result["address"])
        self.assertEqual(result["base_hint"], 0x3FBCD0)

    def test_string_transfer_clobbers_only_destination_registers(self):
        lswi = 31 << 26 | 7 << 21 | 12 << 16 | 6 << 11 | 597 << 1
        stswi = 31 << 26 | 7 << 21 | 11 << 16 | 6 << 11 | 725 << 1
        words = {0: d(15, 28, 0, 0x40), 4: d(15, 12, 0, 0x40),
                 8: lswi, 12: stswi, 16: d(44, 3, 28, 20), 20: 0x4E800020}
        result = {x["pc"]: x for x in flow.run({0: words}, [0])["memory_accesses"]}
        self.assertEqual(result[8]["width"], 6)
        self.assertEqual(result[16]["address"], 0x400014)
        self.assertEqual(flow.register_clobbers({0: words}, 0)[0],
                         frozenset((7, 8, 12, 28)))
        invalid = 31 << 26 | 7 << 21 | 7 << 16 | 6 << 11 | 597 << 1
        self.assertIsNone(flow.register_clobbers({0: {0: invalid, 4: 0x4E800020}}, 0))
        self.assertEqual(flow.run({0: {0: invalid, 4: 0x4E800020}}, [0])
                         ["reachable_instruction_candidates"], 1)

    def test_flow_comparison_rejects_mixed_analyzers_and_never_promotes(self):
        memory = {"function": 4, "access": "read", "width": 4,
                  "floating": True, "form": "indexed"}
        evidence = {"schema": "e38-ppc-cfg-flow-v1", "analyzer_sha256": "a",
                    "image_sha256": "image", "memory_accesses": [memory]}
        result = flow.compare_flows(evidence, evidence)
        self.assertEqual(result["matches"][0]["status"], "candidate")
        self.assertEqual(result["matches"][0]["memory_operation_sequence_similarity"], 1.0)
        self.assertIn("short_operation_sequence", result["matches"][0]["warnings"])
        self.assertIn("unknown_edge_coverage", result["matches"][0]["warnings"])
        self.assertIsNone(result["matches"][0]["source_unresolved_edge_count"])
        evidence["unresolved_edges"] = [{"function": 4, "address": 8}]
        result = flow.compare_flows(evidence, evidence)
        self.assertIn("unresolved_control_flow", result["matches"][0]["warnings"])
        with self.assertRaisesRegex(ValueError, "different analyzer"):
            flow.compare_flows(evidence, {**evidence, "analyzer_sha256": "b"})

    def test_export_is_checked_against_image_and_duplicate_words_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            image = root / "image.bin"
            image.write_bytes(bytes.fromhex("4e800020"))
            (root / "functions.csv").write_text("entry\n00000000\n", encoding="utf-8")
            instruction_file = root / "instructions.csv"
            instruction_file.write_text(
                "function_entry,address,bytes\n00000000,00000000,4e800020\n", encoding="utf-8")
            data, functions = flow.load_export(root, image)
            self.assertEqual(len(data), 4)
            self.assertIn(0, functions[0])
            instruction_file.write_text(
                "function_entry,address,bytes\n00000000,00000000,00000000\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "mismatch"):
                flow.load_export(root, image)
            instruction_file.write_text(
                "function_entry,address,bytes\n00000000,00000000,4e800020\n"
                "00000000,00000000,4e800020\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                flow.load_export(root, image)


if __name__ == "__main__":
    unittest.main()
