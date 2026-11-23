"""Обессахаривание a[i] = v по funny.ru.md:
  a[i] = v;     =>  a = set(a, i, v);
  a[i][j] = v;  =>  _t1 = a[i]; _t1 = set(_t1, j, v); a = set(a, i, _t1);
set - часть семантики, не публичного API. Временные переменные: _t1, _t2, ..."""
import copy

from .nodes import (Function, Assign, ArrayAssign, If, While, Block, Var, Index, Call)


def _lower_assign(lv, value, ctr):
    if isinstance(lv, Var):
        return [Assign([lv], value, pos=lv.pos)]
    base, idx = lv.base, lv.index
    if isinstance(base, Var):
        call = Call("set", [copy.deepcopy(base), idx, value], pos=lv.pos)
        if base.ty is not None:          # HW3: set(a, i, v) имеет тип массива
            call.ty = base.ty
        return [Assign([copy.deepcopy(base)], call, pos=lv.pos)]
    ctr[0] += 1
    t = Var(f"_t{ctr[0]}", pos=lv.pos)
    out = [Assign([t], base, pos=lv.pos),
           Assign([copy.deepcopy(t)], Call("set", [copy.deepcopy(t), idx, value]), pos=lv.pos)]
    return out + _lower_assign(base, copy.deepcopy(t), ctr)


def _lower(stmt, ctr):
    if isinstance(stmt, ArrayAssign):
        return _lower_assign(stmt.target, stmt.value, ctr)
    if isinstance(stmt, Block):
        out = []
        for s in stmt.statements:
            out.extend(_lower(s, ctr))
        return [Block(out, pos=stmt.pos)]
    if isinstance(stmt, If):
        els = _one(stmt.else_branch, ctr) if stmt.else_branch is not None else None
        return [If(stmt.cond, _one(stmt.then_branch, ctr), els, pos=stmt.pos)]
    if isinstance(stmt, While):
        return [While(stmt.cond, stmt.invariant, _one(stmt.body, ctr), pos=stmt.pos)]
    return [stmt]


def _one(stmt, ctr):
    r = _lower(stmt, ctr)
    return r[0] if len(r) == 1 else Block(r, pos=stmt.pos)


def desugar(module):
    """Копия модуля без ArrayAssign (исходное дерево не меняется)."""
    m = copy.deepcopy(module)
    for item in m.items:
        if isinstance(item, Function):
            item.body = _one(item.body, [0])
    return m
