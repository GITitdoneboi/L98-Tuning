#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Inventory straight-line lookup-call candidates against known XDF cell spans."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import struct
from e38map import parse_xdf, _reject_image_output
from ppc_evidence import branch_target
from ppc_flow import UNKNOWN, transfer

def index_calls(image,start,end,lo,hi,prefix=64):
    if not 0<=start<end<=len(image) or (start|end)&3 or not 0<=lo<hi<=len(image):
        raise ValueError("invalid bounds")
    regs=UNKNOWN; out=[]
    for pc in range(start,end,4):
        w=struct.unpack_from(">I",image,pc)[0]
        op=w>>26
        if op==18 and w&1:
            dest=branch_target(w,pc); ptr=regs[3]
            if ptr is not None and lo<=ptr<hi and 0<=dest<=len(image)-prefix:
                out.append({"pc":pc,"pointer":ptr,"helper":dest,
                            "prefix":hashlib.sha256(image[dest:dest+prefix]).hexdigest()})
        if op in (16,18,19): regs=UNKNOWN
        else: regs,_,_=transfer(w,regs)
    return out

def catalog(source,target,items,start,end,lo,hi,prefix=64):
    a=index_calls(source,start,end,lo,hi,prefix);b=index_calls(target,start,end,lo,hi,prefix)
    by_ptr=defaultdict(list);by_helper=defaultdict(list)
    for x in a: by_ptr[x["pointer"]].append(x)
    for x in b: by_helper[x["prefix"]].append(x)
    results=[]
    for item in items:
        cell=item["address"]; size=item["data_size_bytes"]
        record={"unique_id":item["unique_id"],"title":item["title"],"source_cell":cell,
                "source_cell_size":size,"source_shape":[item["rows"],item["columns"],item["element_bits"]],
                "candidates":[],"status":"candidate_only"}
        if cell is None or not 0<=cell<=len(source)-size:
            record["status"]="unsupported_cell_span";results.append(record);continue
        matches=defaultdict(list)
        # Offsets 0..4 are hypotheses only—not inferred table headers.
        for gap in range(5):
            src=cell-gap
            if src<0:continue
            for x in by_ptr[src]:
                for y in by_helper[x["prefix"]]:
                    dest=y["pointer"]+gap
                    if not 0<=dest<=len(target)-size:continue
                    if gap and source[src:cell]!=target[y["pointer"]:dest]:continue
                    matches[dest].append({"source_call":x,"target_call":y,"assumed_header_gap":gap})
        for dest,evidence in sorted(matches.items()):
            record["candidates"].append({"target_cell_candidate":dest,"evidence":evidence,
                    "raw_payload_equal":source[cell:cell+size]==target[dest:dest+size],"status":"candidate"})
        if not record["candidates"]:record["status"]="no_candidate_under_bounded_search"
        results.append(record)
    return {"source_sha256":hashlib.sha256(source).hexdigest(),"target_sha256":hashlib.sha256(target).hexdigest(),
            "scan_range":[start,end],"table_range":[lo,hi],"helper_prefix_bytes":prefix,
            "source_indexed_calls":len(a),"target_indexed_calls":len(b),"items":results,
            "summary":{"items":len(results),"items_with_code_candidates":sum(bool(x["candidates"]) for x in results),
                       "candidate_locations":sum(len(x["candidates"]) for x in results),"verified":0},
            "limitations":["R3 constant at direct call is only a possible table argument.",
                "Offsets 0..4 from a cell span are assumed and header bytes must match when offset>0.",
                "Matching helper prefix and header bytes is not proof of unique table identity.",
                "All aligned words in range scanned; branches clear constants; no exhaustive call or alias recovery.",
                "Source XDF names, axes, units and target cell locations are unverified; no XDF export."]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("source-bin","target-bin","source-xdf","out"):p.add_argument("--"+n,type=Path,required=True)
    for n in ("start","end","table-start","table-end"):p.add_argument("--"+n,type=lambda x:int(x,0),required=True)
    a=p.parse_args()
    _reject_image_output(a.out,[a.source_bin,a.target_bin,a.source_xdf])
    xdf=parse_xdf(a.source_xdf)
    r=catalog(a.source_bin.read_bytes(),a.target_bin.read_bytes(),xdf["items"],a.start,a.end,a.table_start,a.table_end)
    r["source_xdf_sha256"]=xdf["sha256"]
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(r["summary"]))
if __name__=="__main__":main()
