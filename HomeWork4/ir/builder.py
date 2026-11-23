"""Lower checked Funny AST nodes to three-address IR."""

class Builder:
    def __init__(self):
        self.blocks, self.current, self.temp_id, self.label_id = [], None, 0, 0

    def temp(self):
        self.temp_id += 1
        return f"%t{self.temp_id}"

    def label(self, prefix="L"):
        self.label_id += 1
        return f"{prefix}{self.label_id}"

    def start(self, label=None):
        b = {"label": label or self.label(), "instructions": [], "terminator": None}
        self.blocks.append(b); self.current = b

    def emit(self, op, dest=None, args=(), **attrs):
        ins = {"op": op, "dest": dest, "args": list(args)}
        ins.update(attrs); self.current["instructions"].append(ins)
        return dest

    def term(self, op, **attrs): self.current["terminator"] = {"op": op, **attrs}

    def expr(self, n):
        k = type(n).__name__
        if k == "Num": return n.value
        if k == "BoolLit": return bool(n.value)
        if k == "Var": return n.name
        if k == "Index":
            a, i = self.expr(n.base), self.expr(n.index); t = self.temp(); self.emit("load_index", t, [a, i]); return t
        if k == "Unary":
            a = self.expr(n.operand); t = self.temp(); self.emit("unary" + n.op, t, [a]); return t
        if k == "BinOp":
            a, b = self.expr(n.left), self.expr(n.right); t = self.temp(); self.emit("bin" + n.op, t, [a,b]); return t
        if k in ("Compare", "Logic"):
            a, b = self.expr(n.left), self.expr(n.right); t=self.temp(); self.emit(k.lower()+"_"+n.op,t,[a,b]); return t
        if k == "Not":
            a=self.expr(n.operand); t=self.temp(); self.emit("not",t,[a]); return t
        if k == "ExprCond": return self.expr(n.expr)
        if k == "Call":
            args=[self.expr(x) for x in n.args]; t=self.temp(); self.emit("call",t,args,name=n.name); return t
        if k == "FormulaRef":
            args=[self.expr(x) for x in n.args]; t=self.temp(); self.emit("formula",t,args,name=n.name); return t
        if k == "Quantifier":
            t=self.temp(); self.emit("quantifier",t,[self.expr(n.body)],kind=n.kind,var=n.var); return t
        raise ValueError("unsupported expression: "+k)

    def stmt(self,n):
        k=type(n).__name__
        if k == "Block":
            for s in n.statements: self.stmt(s)
        elif k == "Assign":
            if type(n.value).__name__ == "Call" and len(n.targets)>1:
                args=[self.expr(x) for x in n.value.args]; ts=[self.temp() for _ in n.targets]
                self.emit("call_multi",None,args,name=n.value.name,dests=ts)
                for target,t in zip(n.targets,ts): self.emit("copy",target.name,[t])
            else:
                v=self.expr(n.value)
                if len(n.targets)==1: self.emit("copy",n.targets[0].name,[v])
                else: self.emit("unpack",None,[v],targets=[x.name for x in n.targets])
        elif k == "ArrayAssign":
            a=self.expr(n.target.base); i=self.expr(n.target.index); v=self.expr(n.value)
            self.emit("store_index",None,[a,i,v],target=n.target.base.name)
        elif k == "If":
            cond=self.expr(n.cond); yes,no,join=self.label("if_yes"),self.label("if_no"),self.label("if_end")
            self.term("branch",cond=cond,true=yes,false=no)
            self.start(yes); self.stmt(n.then_branch)
            if self.current["terminator"] is None: self.term("jump",target=join)
            self.start(no)
            if n.else_branch is not None: self.stmt(n.else_branch)
            if self.current["terminator"] is None: self.term("jump",target=join)
            self.start(join)
        elif k == "While":
            head,body,done=self.label("while_head"),self.label("while_body"),self.label("while_end")
            self.term("jump",target=head); self.start(head)
            if n.invariant is not None: self.emit("invariant",None,[self.expr(n.invariant)])
            c=self.expr(n.cond); self.term("branch",cond=c,true=body,false=done)
            self.start(body); self.stmt(n.body)
            if self.current["terminator"] is None: self.term("jump",target=head)
            self.start(done)
        elif k in ("Assert","Assume"): self.emit(k.lower(),None,[self.expr(n.pred)])
        elif k == "ErrorNode": self.emit("error",None,[n.message])
        else: raise ValueError("unsupported statement: "+k)


def lower(module):
    """Lower a checked HW3 module. Returns JSON-serializable functions/formulas."""
    out=[]
    for item in module.items:
        b=Builder(); b.start("entry")
        if type(item).__name__ == "Function":
            if item.requires is not None: b.emit("requires",None,[b.expr(item.requires)])
            b.stmt(item.body)
            if b.current["terminator"] is None: b.term("return",values=[x.name for x in item.returns])
            if item.ensures is not None:
                # Evaluate postcondition before the return and retain its explicit marker.
                old=b.current["terminator"]; b.current["terminator"]=None
                pred=b.expr(item.ensures); b.emit("ensures",None,[pred]); b.current["terminator"]=old
            out.append({"kind":"function","name":item.name,"params":[x.name for x in item.params],
                        "returns":[x.name for x in item.returns],"locals":item.sym or [],"blocks":b.blocks,
                        "temps":b.temp_id})
        else:
            v=b.expr(item.body); b.term("return_predicate",value=v)
            out.append({"kind":"formula","name":item.name,"params":[x.name for x in item.params],
                        "blocks":b.blocks,"temps":b.temp_id})
    return out


