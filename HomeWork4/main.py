"""Funny pipeline through HW3 plus HW4 intermediate representation."""
import argparse, json, sys
from funny_types import check_source
from ir import lower, optimize, cfg, allocate

def main():
    ap=argparse.ArgumentParser(description="Funny IR, CFG, optimizations and register allocation")
    ap.add_argument("file",nargs="?"); ap.add_argument("-e","--expr")
    ap.add_argument("--no-const",action="store_true"); ap.add_argument("--no-algebra",action="store_true")
    ap.add_argument("--no-dce",action="store_true"); ap.add_argument("--cse",action="store_true")
    ap.add_argument("--cfg",action="store_true",help="include predecessor/successor lists")
    ap.add_argument("--allocation",action="store_true",help="include interference graph and coloring")
    ap.add_argument("--before",action="store_true",help="include unoptimized IR")
    ap.add_argument("--text",action="store_true",help="print readable three-address IR")
    a=ap.parse_args()
    if a.expr is not None: source,name=a.expr,"<строка>"
    elif a.file: source,name=open(a.file,encoding="utf-8").read(),a.file
    else: source,name=sys.stdin.read(),"<stdin>"
    result=check_source(source)
    if result.errors:
        for d in result.errors: print(f"{name}:{d.line}:{d.col}: ошибка [{d.kind}]: {d.message}",file=sys.stderr)
        return 1
    raw=lower(result.module)
    opt=[optimize(f,not a.no_const,not a.no_algebra,not a.no_dce,a.cse) for f in raw]
    for f in opt:
        if a.cfg: f["cfg"]=cfg(f)
        if a.allocation: f["allocation"]=allocate(f)
    if a.before: output={"before":raw,"after":opt}
    else: output=opt
    if a.text: print(format_text(output)); return 0
    print(json.dumps(output,ensure_ascii=False,indent=2)); return 0

def format_text(value):
    fs=value.get("after",[]) if isinstance(value,dict) else value
    lines=[]
    for f in fs:
        lines.append(f"{f['kind']} {f['name']} ({f.get('temps',0)} temps)")
        for b in f["blocks"]:
            lines.append(b["label"]+":")
            for i in b["instructions"]:
                lhs=(i.get("dest")+" = ") if i.get("dest") else ""
                args=", ".join(map(str,i.get("args",[])))
                extra=(" "+i["name"]) if i.get("name") else ""
                lines.append("  "+lhs+i["op"]+extra+(" "+args if args else ""))
            t=b.get("terminator") or {}
            lines.append("  "+t.get("op","<open>")+" "+json.dumps({k:v for k,v in t.items() if k!="op"},ensure_ascii=False))
        if "allocation" in f: lines.append("  colors="+str(f["allocation"]["color_count"]))
    return "\n".join(lines)

if __name__=="__main__": raise SystemExit(main())
