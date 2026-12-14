#!/usr/bin/env python3
"""Reproducible offline verification of selected v4 numeric and local CFG evidence."""
import argparse
import hashlib
import json
import random
import struct
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"work"/"e38-map-engine"))
from ppc_flow import analyze
from ppc_lookup import emulate_raw, signed_curve, signed_byte_map, linear_u16, signed_blend

PROFILES=(
    dict(name="12624402",digest="d7bb0384a75ec1a38800e5968833d35edc42e7bdfdcb4e9aa17d6cc9f25e833c",
         code=[0x170a90,0x171534],jump=0x170aec,reg=29,state=0x3fc906,
         curve=0x14a80,curves=[0x1fa04c,0x1fa008,0x1f9b04,0x1f9998,0x1f9a20],
         map=0x14d50,header=0x1f9554,norm=0x14f48,normaxis=0x1f6cb4,floor=0x13c8c,blend=0x12fdc,
         override=[0xf3e78,0xf3f5c,0x24223e,0xf3efc,0x1e0ef8],
         error_writer=[0x10bc90,0x10bd98,0x3fdf0a,0x10bd7c]),
    dict(name="12607218",digest="6ef498b09329b39361265d42338d5e501655e688bfab3de7de8c032a43da6575",
         code=[0x1530a4,0x1539f8],jump=0x153100,reg=30,state=0x3fc91a,
         curve=0x133d0,curves=[0x1f9db4,0x1f9d70,0x1f986c,0x1f9700,0x1f9788],
         map=0x13720,header=0x1f92bc,norm=0x1454c,normaxis=None,floor=0x14590,blend=0x13324,
         override=[0xe74c8,0xe75ac,0x241e9a,0xe754c,0x1e0fd4],
         error_writer=[0xfb8b4,0xfb988,0x3fde7a,0xfb970]),
)
EXPECTED=[{1},{2},{1,3,5},{1,2,4,5,7},{1,2,3,5,7},{1,2,3,4,7},set(),{1,2,3,4,5}]

def require(ok,msg):
    if not ok: raise ValueError(msg)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("target",type=Path)
    p.add_argument("--out",type=Path);p.add_argument("--quick",action="store_true")
    a=p.parse_args()
    records=[]
    for profile,path in zip(PROFILES,(a.source,a.target)):
        b=path.read_bytes(); name=profile["name"]
        require(len(b)==2097152 and hashlib.sha256(b).hexdigest()==profile["digest"],"image hash mismatch")
        assignments=[]
        for i,entry in enumerate(struct.unpack_from(">8I",b,profile["jump"])):
            r=analyze(b,*profile["code"],entry,{profile["reg"]:profile["state"]},True,addresses=[profile["state"]])
            stores=[{"pc":m["pc"],"value":m["value"]} for m in r["accesses"] if m["access"]=="write"]
            require({m["value"] for m in stores}==EXPECTED[i],f"{name} state {i} assignments disagree")
            require(not r["limit_hit"] and not r["unsupported_pcs"],f"{name} CFG incomplete")
            assignments.append({"entry_state":i,"entry_pc":entry,"stores":stores,
                                "visited":r["visited_instructions"],"opaque_calls":sum(c["kind"]=="call" for c in r["calls_and_indirect_exits"])})
        domain=range(65536) if not a.quick else sorted({0,1,639,640,641,10879,10880,10881,65535,*range(0,65536,251)})
        if profile["normaxis"]:
            h=profile["normaxis"]
            require(struct.unpack_from(">33H",b,h+2)==tuple(range(640,10881,320)),"source axis is not uniform")
        for u in domain:
            args=[profile["normaxis"],u] if profile["normaxis"] else [u,640,10880]
            require(emulate_raw(b,profile["norm"],args,step_limit=200)==linear_u16(u,640,10880),f"axis {name} {u}")
            z=u-32768
            expected=max(0,min(65535,((z+5120)<<16)//20480))
            require(emulate_raw(b,profile["floor"],[z,-5120,15360])==expected,f"floor {name} {z}")
        print(name,"normalized-input checks",len(domain),flush=True)
        # Exhaustive domain for each selected signed correction curve.
        for h in profile["curves"]:
            for u in domain:
                require(signed_curve(b,h,u)==emulate_raw(b,profile["curve"],[h,u]),f"curve {name} {h:#x} {u}")
        print(name,"signed-curve checks",len(domain)*len(profile["curves"]),flush=True)
        grid=sorted({max(0,min(65535,2048*i+d)) for i in range(33) for d in (-1,0,1)})
        pairs=[(x,y) for x in grid for y in grid] if not a.quick else [(x,y) for x in grid[::8] for y in grid[::8]]
        rng=random.Random(381204)
        pairs.extend((rng.randrange(65536),rng.randrange(65536)) for _ in range(10000 if not a.quick else 200))
        h=profile["header"]
        for x,y in pairs:
            require(signed_byte_map(b,h,x,y)==emulate_raw(b,profile["map"],[h,x,y]),f"map {name} {x} {y}")
        print(name,"2D checks",len(pairs),flush=True)
        rng=random.Random(381204)
        blend_cases=[(x,y,t) for x in (-32768,-1,0,1,32767) for y in (-32768,-1,0,1,32767) for t in (0,1,32768,65534,65535)]
        blend_cases.extend((rng.randint(-32768,32767),rng.randint(-32768,32767),rng.randrange(65536)) for _ in range(10000 if not a.quick else 200))
        for x,y,t in blend_cases:
            require(signed_blend(x,y,t)==emulate_raw(b,profile["blend"],[x,y,t]),f"blend {name} {x} {y} {t}")
        evidence={}
        for kind in ("override","error_writer"):
            start,end,address,store,*extra=profile[kind]
            f=analyze(b,start,end,start,abi_preserved=True,addresses=[address])
            require(any(m["pc"]==store and m["access"]=="write" and m["address"]==address for m in f["accesses"]),f"{name} {kind} not recovered")
            evidence[kind]={"address":address,"store_pc":store,"flow_entry":start}
            if extra:
                require(struct.unpack_from(">HhhB",b,extra[0])==(40,5632,640,1),"override threshold bytes altered")
                evidence[kind]["raw_thresholds"]=list(struct.unpack_from(">HhhB",b,extra[0]))
        print(name,"blend checks",len(blend_cases),"and additional writer checks passed",flush=True)
        records.append({"os_label":name,"sha256":profile["digest"],"local_state_assignments":assignments,
            "normalizer_checks_each":len(domain),"selected_curve_checks":len(domain)*len(profile["curves"]),
            "map_checks":len(pairs),"blend_checks":len(blend_cases),"additional_writer_evidence":evidence,"runtime":False})
    result={"records":records,"assumptions":["PC equals file offsets","Conventional callee-saved PPC registers",
        "Normalized input domain and observed dimensions only","Raw-word subset interpreter is an independent model, not a full CPU emulator",
        "Conditional paths over-approximated; physical meanings unverified"]}
    if a.out: a.out.write_text(json.dumps(result,indent=2)+"\n")
    print("Selected offline v4 checks passed.")
if __name__=="__main__": main()
