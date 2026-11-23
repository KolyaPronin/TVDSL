"""Control-flow graph helpers for IR functions."""

def successors(fn):
    labels={b["label"] for b in fn["blocks"]}
    for b in fn["blocks"]:
        t=b.get("terminator") or {}; op=t.get("op")
        s=[t[x] for x in ("target","true","false") if x in t]
        yield b["label"],[x for x in s if x in labels]


def cfg(fn):
    succ=dict(successors(fn)); pred={k:[] for k in succ}
    for a,targets in succ.items():
        for x in targets: pred[x].append(a)
    return {"successors":succ,"predecessors":pred}


