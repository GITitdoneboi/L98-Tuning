#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Summarize bounded payload and code-candidate records without verifying any."""
import argparse
import json
from pathlib import Path
from e38map import _reject_image_output

def summarize(raw,code):
    maps={i["unique_id"]:i for i in code["items"]}
    combined=[]
    if raw["source_xdf"]["sha256"]!=code["source_xdf_sha256"] or raw["source_binary"]["sha256"]!=code["source_sha256"] or raw["target_binary"]["sha256"]!=code["target_sha256"]:
        raise ValueError("raw/code evidence inputs differ")
    for i in raw["items"]:
        k=maps[i["source_unique_id"]]
        if i["source_address"]!=k["source_cell"]:raise ValueError("source cell differs")
        a={v["target_offset"] for v in i["candidates"]}
        b={v["target_cell_candidate"] for v in k["candidates"]}
        combined.append({"id":i["source_unique_id"],"title":i["source_title"],
            "source_cell":i["source_address"],"raw_candidate_count":len(a),"code_candidate_count":len(b),
            "cross_method_agreement":sorted(a&b),"code_only_locations":sorted(b-a),
            "raw_search_limited":i.get("search",{}).get("search_limited"),"status":"candidate_only" if a or b else "no_candidate_under_two_bounded_methods"})
    summary={"items":len(combined),"raw_items":sum(bool(i["raw_candidate_count"]) for i in combined),
         "code_items":sum(bool(i["code_candidate_count"]) for i in combined),
         "either_method_items":sum(bool(i["raw_candidate_count"] or i["code_candidate_count"]) for i in combined),
         "both_methods_items":sum(bool(i["raw_candidate_count"] and i["code_candidate_count"]) for i in combined),
         "location_agreement_items":sum(bool(i["cross_method_agreement"]) for i in combined),
         "no_candidate_items":sum(i["status"].startswith("no_candidate") for i in combined),"verified":0}
    return {"summary":summary,"source_xdf_sha256":code["source_xdf_sha256"],"source_sha256":code["source_sha256"],
            "target_sha256":code["target_sha256"],"items":combined,"limitations":code["limitations"]+
            ["Raw and code locators are not independent semantic validation; both are bounded."]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("raw","code","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();_reject_image_output(a.out,[a.raw,a.code])
    result=summarize(json.loads(a.raw.read_text()),json.loads(a.code.read_text()))
    a.out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result["summary"]))
if __name__=="__main__":main()
