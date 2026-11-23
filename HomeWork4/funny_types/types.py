"""Типы Funny и унификация (HW3).

Типы:  INT (int), ARR (int[]), BOOL (логические условия/предикаты), ERR (тип
после уже найденной ошибки - подавляет каскад сообщений).
TVar - переменная типа локальной переменной без аннотации (вывод типов):
связывается унификацией с первым подходящим типом (из присваивания или из
контекста: арифметика => int, a[i] => a: int[], length(x) => x: int[]).
Составных типов нет, поэтому унификация - связывание переменных (occurs-check не нужен).
"""


class Prim:
    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return self.name


INT = Prim("int")
ARR = Prim("int[]")
BOOL = Prim("bool")
ERR = Prim("error")


class TVar:
    def __init__(self, name, pos):
        self.name, self.pos = name, pos
        self.ref = None          # во что связана (Prim или другая TVar)
        self.bound_at = None     # позиция, где тип стал известен (для сообщений)


def from_name(s):
    return {"int": INT, "int[]": ARR}[s]


def prune(t):
    while isinstance(t, TVar) and t.ref is not None:
        t = t.ref
    return t


def unify(a, b, pos):
    """Унифицирует два типа. True - совместимы (переменные типа связаны)."""
    a, b = prune(a), prune(b)
    if a is b:
        return True
    if isinstance(a, TVar):
        a.ref = b
        if isinstance(b, Prim):
            a.bound_at = pos
        return True
    if isinstance(b, TVar):
        b.ref = a
        if isinstance(a, Prim):
            b.bound_at = pos
        return True
    return a is ERR or b is ERR


def show(t):
    """Тип для сообщения; у выведенных типов добавляет, где они выведены."""
    p = prune(t)
    if isinstance(p, TVar):
        return "неизвестный тип"
    if isinstance(t, TVar) and p is not ERR:
        root = t
        while isinstance(root.ref, TVar):
            root = root.ref
        if root.bound_at:
            return f"{p.name} (выведен в {root.bound_at[0]}:{root.bound_at[1]})"
    return p.name


def type_str(t):
    """Тип в виде строки для аннотации AST: int | int[] | bool | (int, int) | error | ?"""
    if isinstance(t, list):
        return "(" + ", ".join(type_str(x) for x in t) + ")"
    p = prune(t)
    return "?" if isinstance(p, TVar) else p.name
