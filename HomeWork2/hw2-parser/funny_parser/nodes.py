"""Узлы AST. Каждый узел: _fields (поля по порядку) и pos = (line, col).
Сравнение узлов (==) игнорирует pos, поэтому AST удобно сверять с эталоном."""


class Node:
    _fields = ()
# объявляется и сохраняется pos каждого узла AST.
    def __init__(self, *args, pos=None):
        if len(args) != len(self._fields):
            raise TypeError(f"{type(self).__name__}: нужно {len(self._fields)} аргументов {self._fields}")
        for f, a in zip(self._fields, args):
            setattr(self, f, a)
        self.pos = pos

    def __eq__(self, other):
        return type(self) is type(other) and all(
            getattr(self, f) == getattr(other, f) for f in self._fields)

    __hash__ = None

    def __repr__(self):
        return f"{type(self).__name__}({', '.join(repr(getattr(self, f)) for f in self._fields)})"


def _node(name, *fields):
    return type(name, (Node,), {"_fields": fields})


# --- модуль и определения ---
Module = _node("Module", "items")
Function = _node("Function", "name", "params", "requires", "returns", "ensures", "uses", "body")
Formula = _node("Formula", "name", "params", "body")
VarDef = _node("VarDef", "name", "type")            # type: "int" | "int[]"
LocalVarDef = _node("LocalVarDef", "name", "type")  # type: "int" | "int[]" | None
# --- операторы ---
Assign = _node("Assign", "targets", "value")        # targets: [Var]; >1 => кортеж, value=Call
ArrayAssign = _node("ArrayAssign", "target", "value")  # target: Index (сахар)
If = _node("If", "cond", "then_branch", "else_branch")
While = _node("While", "cond", "invariant", "body")
Block = _node("Block", "statements")
Assert = _node("Assert", "pred")
Assume = _node("Assume", "pred")
# --- выражения ---
Num = _node("Num", "value")
Var = _node("Var", "name")
Index = _node("Index", "base", "index")
Call = _node("Call", "name", "args")
Unary = _node("Unary", "op", "operand")
BinOp = _node("BinOp", "op", "left", "right")
# --- условия и предикаты ---
BoolLit = _node("BoolLit", "value")
Compare = _node("Compare", "op", "left", "right")
Not = _node("Not", "operand")
Logic = _node("Logic", "op", "left", "right")       # op: "and" | "or" | "->"
Quantifier = _node("Quantifier", "kind", "var", "body")  # kind: "forall" | "exists"
FormulaRef = _node("FormulaRef", "name", "args")
# --- ошибка (заглушка при восстановлении) ---
ErrorNode = _node("ErrorNode", "message")


def to_dict(node, with_pos=False):
    """AST -> словарь (для JSON). Ключ "node" - имя класса."""
    if isinstance(node, Node):
        d = {"node": type(node).__name__}
        for f in node._fields:
            d[f] = to_dict(getattr(node, f), with_pos)
        if with_pos and node.pos:
            d["pos"] = list(node.pos)
        return d
    if isinstance(node, list):
        return [to_dict(x, with_pos) for x in node]
    return node


def _label(node):
    parts = []
    for f in node._fields:
        v = getattr(node, f)
        if v is not None and not isinstance(v, (Node, list)):
            parts.append(f"{f}={v}")
    return type(node).__name__ + (" " + " ".join(parts) if parts else "")


def _walk(node, prefix, lines):
    ch = [(f, getattr(node, f)) for f in node._fields
          if isinstance(getattr(node, f), (Node, list))]
    for k, (f, v) in enumerate(ch):
        last = k == len(ch) - 1
        conn, ext = ("└─ ", "   ") if last else ("├─ ", "│  ")
        if isinstance(v, Node):
            lines.append(f"{prefix}{conn}{f}: {_label(v)}")
            _walk(v, prefix + ext, lines)
        else:
            lines.append(f"{prefix}{conn}{f}[{len(v)}]")
            for j, x in enumerate(v):
                l2 = j == len(v) - 1
                c2, e2 = ("└─ ", "   ") if l2 else ("├─ ", "│  ")
                lines.append(f"{prefix}{ext}{c2}{_label(x)}")
                _walk(x, prefix + ext + e2, lines)


def pretty(node):
    """Человеко-читаемое дерево."""
    lines = [_label(node)]
    _walk(node, "", lines)
    return "\n".join(lines)
