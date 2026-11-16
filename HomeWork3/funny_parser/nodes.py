"""Узлы AST. Каждый узел: _fields (поля по порядку), pos = (строка, столбец).
HW3 добавляет аннотации, которые заполняет проверка типов:
  ty  - тип выражения/объявления ("int" | "int[]" | "bool" | "(int, int)" | "error"), у неразмеченных None;
  sym - только у Function: таблица символов функции (список словарей).
Сравнение узлов (==) учитывает только _fields, поэтому AST из HW2 сравнивается как раньше."""


class Node:
    _fields = ()
    ty = None     # тип (аннотация HW3)
    sym = None    # таблица символов (только Function, HW3)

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
LocalVarDef = _node("LocalVarDef", "name", "type")  # type: "int" | "int[]" | None (тип выводится)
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
# выражение на месте условия (только при lenient_conditions): ошибку типа даёт HW3, а не парсер
ExprCond = _node("ExprCond", "expr")
# --- ошибка (заглушка при восстановлении) ---
ErrorNode = _node("ErrorNode", "message")


def to_dict(node, with_pos=False, with_types=False):
    """AST -> словарь (для JSON). "node" - имя класса; с with_types добавляются
    "ty" (тип узла) и "symbols" (таблица символов функции)."""
    if isinstance(node, Node):
        d = {"node": type(node).__name__}
        for f in node._fields:
            d[f] = to_dict(getattr(node, f), with_pos, with_types)
        if with_pos and node.pos:
            d["pos"] = list(node.pos)
        if with_types:
            if node.ty is not None:
                d["ty"] = node.ty
            if node.sym is not None:
                d["symbols"] = node.sym
        return d
    if isinstance(node, list):
        return [to_dict(x, with_pos, with_types) for x in node]
    return node


def _label(node, types=False):
    parts = []
    for f in node._fields:
        v = getattr(node, f)
        if v is not None and not isinstance(v, (Node, list)):
            parts.append(f"{f}={v}")
    s = type(node).__name__ + (" " + " ".join(parts) if parts else "")
    if types and node.ty is not None:
        s += f"  : {node.ty}"
    return s


def _walk(node, prefix, lines, types):
    ch = [(f, getattr(node, f)) for f in node._fields
          if isinstance(getattr(node, f), (Node, list))]
    for k, (f, v) in enumerate(ch):
        last = k == len(ch) - 1
        conn, ext = ("└─ ", "   ") if last else ("├─ ", "│  ")
        if isinstance(v, Node):
            lines.append(f"{prefix}{conn}{f}: {_label(v, types)}")
            _walk(v, prefix + ext, lines, types)
        else:
            lines.append(f"{prefix}{conn}{f}[{len(v)}]")
            for j, x in enumerate(v):
                l2 = j == len(v) - 1
                c2, e2 = ("└─ ", "   ") if l2 else ("├─ ", "│  ")
                lines.append(f"{prefix}{ext}{c2}{_label(x, types)}")
                _walk(x, prefix + ext + e2, lines, types)


def pretty(node, types=False):
    """Человеко-читаемое дерево; types=True показывает тип каждого узла (`: int`)."""
    lines = [_label(node, types)]
    _walk(node, "", lines, types)
    return "\n".join(lines)
