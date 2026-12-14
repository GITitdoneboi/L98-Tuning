#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Bounded, entry-seeded PPC constant propagation for offline evidence.

This is not a disassembler or execution model. Conditional paths are
over-approximated, memory reads are unknown, and the optional ABI-preserved
register assumption is explicit. All outputs are candidates.
"""
from collections import deque
import hashlib
import struct
from ppc_evidence import signed16, branch_target, MEMORY, INDEXED

MASK = 0xffffffff
UNKNOWN = (None,) * 32
# D and X update forms; successful accesses modify the base register.
D_UPDATE = {33: ("read",4), 35: ("read",1), 37: ("write",4),
            39: ("write",1), 41: ("read",2), 43: ("read",2), 45: ("write",2)}
FP_D = {48: ("read",4), 49: ("read",4), 50: ("read",8), 51: ("read",8),
        52: ("write",4), 53: ("write",4), 54: ("write",8), 55: ("write",8)}
FP_X = {535: ("read",4), 567: ("read",4), 599: ("read",8), 631: ("read",8),
        663: ("write",4), 695: ("write",4), 727: ("write",8), 759: ("write",8)}
X_UPDATE = {55: ("read",4), 119: ("read",1), 311: ("read",2),
            375: ("read",2), 183: ("write",4), 247: ("write",1), 439: ("write",2)}


def cond_destination(word, pc):
    d = word & 0xfffc
    return ((0 if word & 2 else pc) + signed16(d)) & MASK


def signed(v, bits):
    v &= (1 << bits) - 1
    return v - (1 << bits) if v & (1 << (bits-1)) else v


def mask_ppc(mb, me):
    return sum(1 << (31-b) for b in range(32)
               if (mb <= b <= me if mb <= me else b >= mb or b <= me))


def transfer(word, regs):
    """Return (registers, memory candidate, unsupported). No implicit ROM reads."""
    out = list(regs)
    op, rt, ra, rb = word >> 26, (word >> 21)&31, (word >> 16)&31, (word >> 11)&31
    xo, imm = (word >> 1)&1023, word & 0xffff
    def setreg(i, value):
        out[i] = None if value is None else value & MASK
    def g(i):
        return regs[i]
    def func(i, j, f):
        return f(g(i),g(j)) if g(i) is not None and g(j) is not None else None
    mem = None
    if op in (14,15,12,13,7,8):
        val = 0 if ra == 0 and op in (14,15) else g(ra)
        amount = signed16(imm) * (65536 if op == 15 else 1)
        if val is not None:
            val = val * amount if op == 7 else amount-val if op == 8 else val+amount
        setreg(rt,val)
    elif op in (24,25,26,27,28,29):
        amount = imm << (16 if op in (25,27,29) else 0)
        v = g(rt)
        setreg(ra,None if v is None else v | amount if op in (24,25)
               else v ^ amount if op in (26,27) else v & amount)
    elif op in (20,21,23):
        sh = rb if op != 23 else g(rb)
        v = g(rt)
        if v is None or sh is None:
            setreg(ra,None)
        else:
            sh &= 31
            rot = ((v << sh) | (v >> (32-sh))) & MASK
            m = mask_ppc((word>>6)&31,(word>>1)&31)
            setreg(ra,(rot&m) if op != 20 else None if g(ra) is None else
                   (g(ra)&~m)|(rot&m))
    elif op in (MEMORY | D_UPDATE | FP_D) or (op == 31 and xo in (INDEXED | X_UPDATE | FP_X)):
        indexed = op == 31
        floating = xo in FP_X if indexed else op in FP_D
        kind,width = (INDEXED | X_UPDATE | FP_X)[xo] if indexed else (MEMORY | D_UPDATE | FP_D)[op]
        updating = xo in (X_UPDATE | {567:None,631:None,695:None,759:None}) if indexed else op in D_UPDATE or op in (49,51,53,55)
        base = 0 if ra == 0 and not updating else g(ra)
        extra = g(rb) if indexed else signed16(imm)
        address = None if base is None or extra is None else (base+extra)&MASK
        mem = {"access":kind, "width":width, "address":address,
               "known_base":base,"index_or_displacement":extra,
               "base_register":ra,"index_register":rb if indexed else None,
               "value":(g(rt)&((1<<(8*width))-1)) if kind=="write" and not floating and g(rt) is not None else None,
               "register_bank":"fpr" if floating else "gpr",
               "form":"indexed" if indexed else "displacement","update":updating}
        if kind=="read" and not floating:
            setreg(rt,None)
        if updating:
            setreg(ra,address)
    elif op == 46:  # lmw
        out[rt:] = [None] * (32-rt)
    elif op == 47:  # stmw: no GPR destination; no references emitted
        pass
    elif op in (10,11,16,18,59,63):
        pass
    elif op == 19 and xo in (16,528,0,33,129,193,225,257,289,417,449,150):
        pass  # branches/CR operations/isync: no GPR writes
    elif op == 31:
        if xo in (0,32,144,467,512,598,854):  # compare, mtcr, mtspr, mcrxr, sync
            pass
        elif xo in (339,19):  # mfspr/mfcr
            setreg(rt,None)
        elif xo in (444,28,60,316,476,124,412,284):
            f={444:lambda a,b:a|b,28:lambda a,b:a&b,60:lambda a,b:a&~b,
               316:lambda a,b:a^b,476:lambda a,b:~(a&b),124:lambda a,b:~(a|b),
               412:lambda a,b:a|~b,284:lambda a,b:~(a^b)}[xo]
            setreg(ra,func(rt,rb,f))
        elif xo in (26,954,922):
            v=g(rt)
            setreg(ra,None if v is None else (32-v.bit_length()) if xo==26 else
                   signed(v,8) if xo==954 else signed(v,16) if xo==922 else signed(v,32))
        elif xo in (24,536,792,824):
            v=g(rt); sh=rb if xo==824 else g(rb)
            if v is None or sh is None:
                setreg(ra,None)
            elif xo==24:
                setreg(ra,0 if sh&32 else v<<(sh&31))
            elif xo==536:
                setreg(ra,0 if sh&32 else v>>(sh&31))
            else:
                setreg(ra,signed(v,32)>>(32 if sh&32 else sh&31))
        elif xo in (266,778,40,552,235,747):
            f=(lambda a,b:a+b) if xo in (266,778) else (lambda a,b:b-a) if xo in (40,552) else (lambda a,b:a*b)
            setreg(rt,func(ra,rb,f))
        elif xo in (8,520,10,522,136,648,138,650,200,712,202,714,232,744,234,746,104,616,459,971,491,1003):
            setreg(rt,None)  # carry/overflow/division not modelled
        else:
            return UNKNOWN,None,True
    else:
        return UNKNOWN,None,True
    return tuple(out),mem,False


def merge(a,b):
    return tuple(x if x==y else None for x,y in zip(a,b))


def analyze(image,start,end,entry,initial=None,abi_preserved=False,
            jump_targets=None,addresses=(),max_steps=100000,include_all=False):
    if not 0 <= start <= entry < end <= len(image) or (start|end|entry)&3:
        raise ValueError("invalid aligned bounds or entry")
    if max_steps <= 0:
        raise ValueError("max_steps must be positive")
    initial=initial or {}
    if any(not 0<=i<32 or not 0<=v<=MASK for i,v in initial.items()):
        raise ValueError("invalid initial register")
    jump_targets=jump_targets or {}
    wanted=set(addresses)
    seed=list(UNKNOWN)
    for i,v in initial.items():
        seed[i]=v
    states={entry:tuple(seed)}
    pending=deque([entry])
    steps=0
    def successors(pc,w,regs):
        op=w>>26; xo=(w>>1)&1023
        if op in (16,18):
            dest=branch_target(w,pc) if op==18 else cond_destination(w,pc)
            # Linked branch is conservatively an opaque call; local call
            # destinations and arguments remain evidence, not execution.
            if w&1:
                after=tuple(v if abi_preserved and (i==1 or i>=14) else None
                            for i,v in enumerate(regs))
                return [(pc+4,after)],("call",dest)
            if op==18 or (((w>>21)&31)&20)==20:
                return [(dest,regs)],None
            return [(dest,regs),(pc+4,regs)],None
        if op==19 and xo in (16,528):
            if w&1:
                after=tuple(v if abi_preserved and (i==1 or i>=14) else None
                            for i,v in enumerate(regs))
                return [(pc+4,after)],("indirect_call",None)
            if xo==16:
                return ([] if (((w>>21)&31)&20)==20 else [(pc+4,regs)]),("return_or_indirect_lr",None)
            targets=jump_targets.get(pc,[])
            edges=[(t,regs) for t in targets]
            if (((w>>21)&31)&20)!=20:
                edges.append((pc+4,regs))
            return edges,("supplied_jump" if targets else "unresolved_jump",None)
        return [(pc+4,regs)],None
    while pending and steps<max_steps:
        pc=pending.popleft(); steps+=1
        w=struct.unpack_from(">I",image,pc)[0]
        after,_,_=transfer(w,states[pc])
        edges,_=successors(pc,w,after)
        for dest,s in edges:
            if not start<=dest<end or dest%4:
                continue
            old=states.get(dest)
            merged=s if old is None else merge(old,s)
            if merged!=old:
                states[dest]=merged
                pending.append(dest)
    accesses=[]; calls=[]; unsupported=[]; exits=[]; graph=[]
    for pc,regs in sorted(states.items()):
        w=struct.unpack_from(">I",image,pc)[0]
        after,mem,bad=transfer(w,regs)
        edges,event=successors(pc,w,after)
        graph.extend([pc,d] for d,_ in edges if start<=d<end and not d%4)
        exits.extend([pc,d] for d,_ in edges if not start<=d<end or d%4)
        if bad: unsupported.append(pc)
        if event:
            kind,dest=event
            calls.append({"pc":pc,"kind":kind,"target":dest,
                          "known_arguments":{str(i):regs[i] for i in range(3,11) if regs[i] is not None}})
        if mem:
            a=mem["address"]
            overlap=sorted(t for t in wanted if a is not None and a<=t<a+mem["width"])
            base_match=mem["address"] is None and mem["known_base"] in wanted
            if include_all or overlap or base_match:
                accesses.append(dict(mem,pc=pc,word=f"{w:08x}",
                                     overlapping_queries=overlap,known_base_candidate=base_match))
    return {"sha256":hashlib.sha256(image).hexdigest(),"range":[start,end],"entry":entry,
            "initial_registers":initial,"abi_preserved_assumption":abi_preserved,
            "candidate_only":True,"visited_instructions":len(states),"steps":steps,
            "limit_hit":bool(pending),"accesses":accesses,"control_edges":graph,
            "calls_and_indirect_exits":calls,"out_of_range_edges":exits,
            "unsupported_pcs":unsupported,
            "limitations":["Conditional branches are not predicate-pruned.",
                           "All memory loads are abstract unknown; no RAM contents simulated.",
                           "Calls are opaque. Optional conventional PPC nonvolatile ABI assumption requires independent verification.",
                           "Only user-supplied indirect branch targets are followed.",
                           "Unsupported instructions erase GPR constants; absence is inconclusive.",
                           "Merged values may be unresolved; no runtime or physical semantics are established."]}


def linear_accesses(image,start,end,addresses):
    """More complete straight-line locator; still scans aligned candidate words."""
    if not 0<=start<end<=len(image) or (start|end)&3:
        raise ValueError("invalid aligned interval")
    regs=UNKNOWN
    wanted=set(addresses)
    records=[]
    for pc in range(start,end,4):
        w=struct.unpack_from(">I",image,pc)[0]
        regs,mem,_=transfer(w,regs)
        if w>>26 in (16,18,19): regs=UNKNOWN
        if mem:
            a=mem["address"]
            overlap=sorted(t for t in wanted if a is not None and a<=t<a+mem["width"])
            base_match=a is None and mem["known_base"] in wanted
            if overlap or base_match:
                records.append(dict(mem,pc=pc,word=f"{w:08x}",overlapping_queries=overlap,known_base_candidate=base_match))
    return {"sha256":hashlib.sha256(image).hexdigest(),"range":[start,end],"addresses":sorted(wanted),
            "candidate_only":True,"accesses":records,
            "limitations":["Linear aligned scan may decode data; no control-flow guarantee.",
                           "Branch resets and unknown instructions lose constants.",
                           "No FPR values, pointer-loaded addresses or interval index ranges are inferred."]}


def analyze_calls(image,functions,entry,initial=None,abi_preserved=False,addresses=(),max_functions=128):
    """Follow known direct targets into caller-supplied function bounds.

    Propagates known arguments at call sites. Return values are not propagated
    back; function, context, and traversal caps remain explicit.
    """
    if entry not in functions or max_functions<=0:
        raise ValueError("entry must be a supplied function; positive budget required")
    pending=deque([(entry,initial or {})]); seen=set(); results=[]; omitted=[]
    while pending and len(results)<max_functions:
        pc,args=pending.popleft(); key=(pc,tuple(sorted(args.items())))
        if key in seen: continue
        seen.add(key)
        start,end=functions[pc]
        r=analyze(image,start,end,pc,args,abi_preserved,addresses=addresses)
        results.append(r)
        for c in r["calls_and_indirect_exits"]:
            if c["kind"]!="call": continue
            target=c["target"]
            if target in functions:
                pending.append((target,{int(k):v for k,v in c["known_arguments"].items()}))
            else:
                omitted.append({"pc":c["pc"],"target":target})
    return {"candidate_only":True,"contexts":results,"unprovided_callees":omitted,
            "context_budget_hit":bool(pending),"limitations":["Only supplied function bounds are entered.",
            "Known call arguments propagate inward; opaque return values are not summarized.",
            "Indirect calls and memory-derived arguments remain unresolved."]}


def branch_context(image,flow,pc):
    """Nearest candidate conditional edge exclusively able to reach a site.

    Reachability is over the recorded bounded CFG, not actual predicate proof.
    Loops/shared paths may prevent an exclusive edge.
    """
    forward={}; reverse={}
    for a,b in flow.get("control_edges",[]):
        forward.setdefault(a,set()).add(b)
        reverse.setdefault(b,set()).add(a)
    distance={pc:0}; todo=deque([pc])
    while todo:
        b=todo.popleft()
        for a in reverse.get(b,()):
            if a not in distance:
                distance[a]=distance[b]+1; todo.append(a)
    contexts=[]
    for branch,d in distance.items():
        if branch==pc or branch+4>len(image): continue
        w=struct.unpack_from(">I",image,branch)[0]
        if w>>26!=16 or w&1: continue
        target=cond_destination(w,branch);fall=branch+4
        edges=forward.get(branch,set())
        if target==fall or edges!={target,fall}: continue
        can_take=target in distance; can_fall=fall in distance
        if can_take==can_fall: continue
        contexts.append({"pc":branch,"distance":d,"opcode_bo_bi":f"{w&0xffff0003:08x}",
                         "exclusive_edge":"taken" if can_take else "fallthrough"})
    return min(contexts,key=lambda v:(v["distance"],v["pc"])) if contexts else None


def match_call_tables(source,target,source_flow,target_flow,source_range,target_range,helper_size=64):
    """Discover candidate constant r3 pointers at direct calls in supplied CFGs."""
    if helper_size<4 or helper_size%4:
        raise ValueError("helper size must be positive and aligned")
    def items(image,flow,span):
        lo,hi=span
        if not 0<=lo<hi<=len(image): raise ValueError("invalid table interval")
        if flow["sha256"]!=hashlib.sha256(image).hexdigest(): raise ValueError("flow/image hash mismatch")
        found=[]
        for c in flow["calls_and_indirect_exits"]:
            ptr=c["known_arguments"].get("3")
            dest=c["target"]
            if c["kind"]!="call" or ptr is None or not lo<=ptr<hi or ptr+4>len(image):
                continue
            if dest is None or not 0<=dest<=len(image)-helper_size:
                continue
            pc=c["pc"]
            preceding=None
            if pc>=4:
                preceding=struct.unpack_from(">I",image,pc-4)[0]>>26
            found.append({"pc":pc,"header_candidate":ptr,"callee":dest,
                "helper_prefix_hash":hashlib.sha256(image[dest:dest+helper_size]).hexdigest(),
                "first_header_bytes":image[ptr:ptr+4].hex(),"preceding_opcode":preceding,
                "exclusive_branch_context":branch_context(image,flow,pc)})
        return found
    left=items(source,source_flow,source_range); right=items(target,target_flow,target_range)
    matches=[]
    for a in left:
        for b in right:
            if a["helper_prefix_hash"]==b["helper_prefix_hash"]:
                ca,cb=a["exclusive_branch_context"],b["exclusive_branch_context"]
                same_branch=(ca["opcode_bo_bi"],ca["exclusive_edge"])==(cb["opcode_bo_bi"],cb["exclusive_edge"]) if ca and cb else None
                matches.append({"source":a,"target":b,"same_first_two_bytes":a["first_header_bytes"][:4]==b["first_header_bytes"][:4],
                                "same_exclusive_branch_context":same_branch,
                                "same_preceding_opcode":a["preceding_opcode"]==b["preceding_opcode"],
                                "status":"candidate"})
    return {"candidate_only":True,"source_sites":left,"target_sites":right,"matches":matches,"helper_prefix_bytes":helper_size,
            "limitations":["Candidate r3 constants at direct calls only; may not be table pointers.",
                           "Prefix equality and local header bytes do not prove equivalent function or table semantics.",
                           "Nearest exclusive branch edge is bounded reachability context, not predicate equivalence.",
                           "Selection depends on supplied CFG and table ranges, not complete discovery."]}
