"""Block-local optimization passes for three-address IR."""
from copy import deepcopy

PURE={"bin+","bin-","bin*","unary-","compare_==","compare_!=","compare_<","compare_<=","compare_>","compare_>=","not","logic_and","logic_or","logic_->","copy"}
FOLDABLE=PURE | {"bin/","load_index"}
CSEABLE=FOLDABLE

def _trunc_div(x, y):
    """Integer division rounded toward zero (as in JVM integer division)."""
    q=abs(x)//abs(y)
    return -q if (x < 0) != (y < 0) else q

def optimize(fn, constant_folding=True, algebraic=True, dce=True, cse=False):
    """Run block-local constant propagation/folding, algebraic identities and DCE."""
    f=deepcopy(fn)
    for block in f["blocks"]:
        const={}; aliases={}; available={}; rewritten=[]
        def resolve(x):
            seen=set()
            while isinstance(x,str) and x not in seen:
                seen.add(x)
                if x in const: x=const[x]
                elif x in aliases: x=aliases[x]
                else: break
            return x
        for ins0 in block["instructions"]:
            ins=deepcopy(ins0); ins["args"]=[resolve(x) for x in ins.get("args",[])]
            op=ins["op"]; a=ins["args"]; dest=ins.get("dest")
            if op=="copy" and dest:
                val=a[0]
                if isinstance(val,(int,bool)):
                    const[dest]=val
                    if dest.startswith("%t"):
                        continue
                    rewritten.append(ins)
                    continue
                const.pop(dest,None)
            if algebraic and dest and op.startswith("bin") and len(a)==2:
                x,y=a; simp=None
                if op=="bin+" and y==0: simp=x
                elif op=="bin+" and x==0: simp=y
                elif op=="bin-" and y==0: simp=x
                elif op=="bin*" and (x==0 or y==0): simp=0
                elif op=="bin*" and x==1: simp=y
                elif op=="bin*" and y==1: simp=x
                elif op=="bin/" and y==1: simp=x
                if simp is not None:
                    if dest.startswith("%t"):
                        aliases[dest]=simp
                        continue
                    ins={"op":"copy","dest":dest,"args":[simp]}; op="copy"; a=ins["args"]
            if constant_folding and dest and op in FOLDABLE and a and all(isinstance(x,(int,bool)) for x in a):
                try:
                    x=a[0]; y=a[1] if len(a)>1 else None
                    val={"bin+":lambda:x+y,"bin-":lambda:x-y,"bin*":lambda:x*y,"bin/":lambda:_trunc_div(x,y),
                         "unary-":lambda:-x,"compare_==":lambda:x==y,"compare_!=":lambda:x!=y,
                         "compare_<":lambda:x<y,"compare_<=":lambda:x<=y,"compare_>":lambda:x>y,
                         "compare_>=":lambda:x>=y,"not":lambda:not x,"logic_and":lambda:x and y,
                         "logic_or":lambda:x or y,"logic_->":lambda:(not x) or y}.get(op)
                    if val:
                        folded=val(); const[dest]=folded; continue
                except (ArithmeticError,TypeError,ValueError): pass
            if dest:
                const.pop(dest,None)
                aliases.pop(dest,None)
                if cse and op in CSEABLE:
                    key=(op,tuple(a))
                    if key in available: ins={"op":"copy","dest":dest,"args":[available[key]]}
                    else: available[key]=dest
                if not dest.startswith("%t"):
                    available.clear()
                    aliases.clear()
            if op in ("call","call_multi","store_index"):
                available.clear()
            rewritten.append(ins)
        block["instructions"]=rewritten
        term=block.get("terminator") or {}
        for k in ("cond","value"):
            if k in term: term[k]=resolve(term[k])
        if term.get("op")=="branch" and isinstance(term.get("cond"),(bool,int)):
            target=term["true"] if term["cond"] else term["false"]
            block["terminator"]={"op":"jump","target":target}
        if dce: _dce(block)
    f["temps"] = len({i["dest"] for b in f["blocks"] for i in b["instructions"]
                       if isinstance(i.get("dest"),str) and i["dest"].startswith("%t")})
    return f

def _uses(value):
    if isinstance(value,str) and value.startswith("%t"): return {value}
    if isinstance(value,list): return set().union(*(_uses(x) for x in value)) if value else set()
    return set()

def _dce(block):
    ins=block["instructions"]; live=set(); term=block.get("terminator") or {}
    live|=_uses([v for k,v in term.items() if k not in ("op","target","true","false")])
    kept=[]
    for i in reversed(ins):
        d=i.get("dest"); uses=_uses(i.get("args",[]))
        # Writes to source variables are observable program state, even if no
        # later temporary reads that variable (it may be a return/local/array).
        if d and d.startswith("%t") and d not in live and i["op"] in PURE: continue
        if d: live.discard(d)
        live|=uses; kept.append(i)
    block["instructions"]=list(reversed(kept))


