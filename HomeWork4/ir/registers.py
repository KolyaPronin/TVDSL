"""Liveness analysis and greedy temporary coloring."""
from collections import defaultdict

from .cfg import successors
from .optimize import _uses

def allocate(fn):
    """Block-level liveness, interference graph and deterministic greedy coloring."""
    labels={b["label"]:b for b in fn["blocks"]}; edges=defaultdict(set); defs={}; uses={}
    for b in fn["blocks"]:
        d=set(); u=set()
        for i in b["instructions"]:
            if isinstance(i.get("dest"), str) and i["dest"].startswith("%t"): edges[i["dest"]]
            edges.update({v: edges[v] for v in i.get("dests",[]) if v.startswith("%t")})
            u |= _uses(i.get("args",[]))-d
            if i.get("dest"): d.add(i["dest"])
            d |= set(i.get("dests",[]))
        u |= _uses([v for k,v in (b.get("terminator") or {}).items() if k not in ("op","target","true","false")])-d
        defs[b["label"]],uses[b["label"]]=d,u
    livein={k:set() for k in labels}; liveout={k:set() for k in labels}; succ=dict(successors(fn)); changed=True
    while changed:
        changed=False
        for b in reversed(fn["blocks"]):
            k=b["label"]; o=set().union(*(livein[x] for x in succ[k])) if succ[k] else set(); i=uses[k]|(o-defs[k])
            if o!=liveout[k] or i!=livein[k]: liveout[k],livein[k]=o,i; changed=True
    for b in fn["blocks"]:
        live=set(liveout[b["label"]]); seq=list(b["instructions"])
        for ins in reversed(seq):
            ds=([ins["dest"]] if ins.get("dest") else [])+ins.get("dests",[])
            for d in ds:
                # Source variables already have storage; this allocator colors
                # only compiler-generated temporaries.
                if not isinstance(d, str) or not d.startswith("%t"):
                    live.discard(d)
                    continue
                for x in live:
                    if x!=d: edges[d].add(x); edges[x].add(d)
                live.discard(d)
            live |= _uses(ins.get("args",[]))
    # Include isolated temporaries (those with no interference edges) in coloring.
    for b in fn["blocks"]:
        for i in b["instructions"]:
            for v in ([i.get("dest")] + i.get("dests", [])):
                if isinstance(v,str) and v.startswith("%t"): edges[v]
            for v in _uses(i.get("args",[])): edges[v]
        for v in _uses(b.get("terminator",{})): edges[v]
    colors={}
    for v in sorted(edges,key=lambda x:(-len(edges[x]),x)):
        used={colors[n] for n in edges[v] if n in colors}; c=0
        while c in used: c+=1
        colors[v]=c
    return {"interference":{v:sorted(ns) for v,ns in sorted(edges.items())},"colors":colors,"color_count":max(colors.values(),default=-1)+1}
