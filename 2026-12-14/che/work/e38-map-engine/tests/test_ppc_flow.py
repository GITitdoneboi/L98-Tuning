# SPDX-License-Identifier: GPL-3.0-only
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ppc_flow import analyze, analyze_calls, linear_accesses, match_call_tables, branch_context, transfer
from ppc_lookup import signed_curve, signed_byte_map, linear_u16
from e38map import main
from ppc_catalog import catalog
from ppc_summary import summarize

def ins(*words): return struct.pack(">"+"I"*len(words),*words)
def d(op,rt,ra,imm): return (op<<26)|(rt<<21)|(ra<<16)|(imm&65535)
def x(rt,ra,rb,xo): return (31<<26)|(rt<<21)|(ra<<16)|(rb<<11)|(xo<<1)

class FlowTests(unittest.TestCase):
    def test_branch_retains_pointer_and_memory_overlap(self):
        b=ins(d(15,29,0,64),d(14,29,29,-0x36fa),0x41820008,d(14,12,0,1),d(44,12,29,0),0x4e800020)
        r=analyze(b,0,len(b),0,addresses=[0x3fc907])
        self.assertEqual(len(r["accesses"]),1)
        self.assertEqual(r["accesses"][0]["address"],0x3fc906)
        self.assertIsNone(r["accesses"][0]["value"])  # branch paths disagree
        self.assertFalse(r["limit_hit"])
    def test_unknown_index_preserves_base_candidate(self):
        b=ins(d(15,29,0,64),d(14,29,29,-0x36fa),x(3,29,5,343),0x4e800020)
        m=analyze(b,0,len(b),0,addresses=[0x3fc906])["accesses"][0]
        self.assertIsNone(m["address"]);self.assertTrue(m["known_base_candidate"])
    def test_call_preservation_explicit(self):
        b=ins(d(15,29,0,64),d(14,29,29,-0x36fa),0x48000011,d(14,12,0,2),d(44,12,29,0),0x4e800020,0x4e800020)
        a=analyze(b,0,24,0,addresses=[0x3fc906])
        self.assertFalse(a["accesses"])
        a=analyze(b,0,24,0,abi_preserved=True,addresses=[0x3fc906])
        self.assertEqual(a["accesses"][0]["value"],2)
    def test_float_access_does_not_kill_gpr(self):
        b=ins(d(15,12,0,64),d(48,12,12,-0x100),d(52,12,12,-0xfc),0x4e800020)
        r=linear_accesses(b,0,len(b),[0x3fff00,0x3fff04])
        self.assertEqual([m["register_bank"] for m in r["accesses"]],["fpr"]*2)
        self.assertEqual([m["access"] for m in r["accesses"]],["read","write"])
    def test_branch_indirect_targets_explicit(self):
        b=ins(0x4e800420,0x4e800020,d(14,3,0,7),0x4e800020)
        a=analyze(b,0,len(b),0,jump_targets={0:[8]})
        self.assertEqual(a["visited_instructions"],3)
        self.assertEqual(analyze(b,0,len(b),0)["visited_instructions"],1)
    def test_direct_callee_argument(self):
        b=ins(d(14,3,0,16),0x4800000d,0x4e800020,0,d(44,4,3,0),0x4e800020)
        a=analyze_calls(b,{0:(0,12),16:(16,24)},0,addresses=[16])
        m=a["contexts"][1]["accesses"][0]
        self.assertEqual(m["address"],16)
    def test_discover_pointer_with_gap_and_register_tracking(self):
        # Helper is the same and r3 is actually known at call, not just a nearby lis.
        a=ins(d(14,3,0,32),d(14,5,0,1),0x48000011,0x4e800020,0,0,0x4e800020,0)+b"\x00\x21\x01\x02"
        b=ins(d(14,3,0,36),d(14,5,0,2),0x48000011,0x4e800020,0,0,0x4e800020,0)+b"xxxx\x00\x21\x03\x04"
        fa=analyze(a,0,16,0);fb=analyze(b,0,16,0)
        r=match_call_tables(a,b,fa,fb,(32,36),(36,40),4)
        self.assertEqual(len(r["matches"]),1)
        self.assertEqual(r["matches"][0]["target"]["header_candidate"],36)
        self.assertEqual(r["matches"][0]["status"],"candidate")
    def test_match_rejects_mismatched_flow(self):
        b=ins(0x4e800020);f=analyze(b,0,4,0)
        with self.assertRaises(ValueError): match_call_tables(b,b+b, f,f,(0,4),(0,4),4)
    def test_cli_protects_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"data.bin";p.write_bytes(ins(0x4e800020))
            self.assertEqual(main(["ppc-flow","--binary",str(p),"--start","0","--end","4","--entry","0","--out",str(p)]),2)
            self.assertEqual(p.read_bytes(),ins(0x4e800020))
    def test_exclusive_branch_context(self):
        # Taken and fallthrough lead to different direct-call sites.
        b=ins(0x41820010,d(14,3,0,32),0x48000019,0x4800000c,
              d(14,3,0,36),0x4800000d,0x4e800020,0,0x4e800020,0)
        f=analyze(b,0,28,0)
        self.assertEqual(branch_context(b,f,8)["exclusive_edge"],"fallthrough")
        self.assertEqual(branch_context(b,f,20)["exclusive_edge"],"taken")
    def test_catalog_header_gap_candidate(self):
        a=ins(d(14,3,0,32),0x48000015,0x4e800020,0,0,0,0x4e800020,0)+b"\x00\x21\x11\x22xxxx"
        b=ins(d(14,3,0,36),0x48000015,0x4e800020,0,0,0,0x4e800020,0)+b"xxxx\x00\x21\x33\x44"
        item={"unique_id":"1","title":"test","address":34,"data_size_bytes":2,"rows":1,"columns":2,"element_bits":8}
        r=catalog(a,b,[item],0,12,32,40,prefix=4)
        self.assertEqual(r["items"][0]["candidates"][0]["target_cell_candidate"],38)
        self.assertFalse(r["items"][0]["candidates"][0]["raw_payload_equal"])
        self.assertEqual(r["summary"]["verified"],0)
    def test_summary_rejects_mismatched_hash(self):
        raw={"source_xdf":{"sha256":"x"},"source_binary":{"sha256":"a"},"target_binary":{"sha256":"b"},"items":[]}
        code={"source_xdf_sha256":"y","source_sha256":"a","target_sha256":"b","items":[]}
        with self.assertRaises(ValueError): summarize(raw,code)
    def test_numeric_model_bounds(self):
        self.assertEqual(linear_u16(640,640,10880),0)
        self.assertEqual(linear_u16(10880,640,10880),65535)
        self.assertEqual(linear_u16(5760,640,10880),32768)

if __name__=="__main__":unittest.main()
