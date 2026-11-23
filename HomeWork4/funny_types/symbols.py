"""Символы и сигнатуры."""
from .types import type_str


class Symbol:
    """Переменная функции.
    kind: param | return | local | quant
    how:  parameter | returns | uses | assignment | quantifier (чем объявлена)
    annotated: тип задан явно (параметры, возвраты, `uses x: int`, квантор)."""

    def __init__(self, name, kind, ty, pos, how, annotated):
        self.name, self.kind, self.ty, self.pos = name, kind, ty, pos
        self.how, self.annotated = how, annotated

    def to_dict(self):
        return {"name": self.name, "kind": self.kind, "ty": type_str(self.ty),
                "declared_at": list(self.pos), "declared_by": self.how,
                "annotated": self.annotated}


class Sig:
    """Сигнатура функции или формулы (формула: returns = [])."""

    def __init__(self, node, params, returns):
        self.node, self.params, self.returns = node, params, returns
