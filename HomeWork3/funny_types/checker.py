"""Проверка имён и типов Funny (HW3).

Проходы:
  1. модуль: собираем сигнатуры всех функций и формул (рекурсия и обращения
     вперёд работают), ищем повторные определения;
  2. каждая функция/формула: таблица символов (параметры, возвраты, uses),
     requires -> ensures -> тело, вывод типов локальных (унификация),
     проверка нерешённых типов, финализация аннотаций (node.ty).
Ошибки накапливаются (первая не останавливает проверку); после найденной
ошибки тип выражения = ERR, который молча совместим со всем (нет каскада).
Подробности правил: REPORT.md.
"""
from funny_parser.nodes import Node, Function, Formula
from funny_parser.parser import Diagnostic

from .symbols import Symbol, Sig
from .types import INT, ARR, BOOL, ERR, TVar, from_name, prune, show, type_str, unify

KIND_RU = {"param": "параметр", "return": "возвращаемое значение",
           "local": "локальная переменная", "quant": "переменная квантора"}


def startpos(n):
    """Позиция начала выражения (у a[i][j] - позиция `a`, а не скобки)."""
    while type(n).__name__ == "Index":
        n = n.base
    return n.pos or (1, 1)


class Checker:
    def __init__(self):
        self.errors, self._seen = [], set()
        self.funcs, self.formulas = {}, {}
        self.scopes, self.symbols = [{}], []
        self.allowed, self.ctx_name, self.ctx_hint = set(), "", ""
        self.first_assign = {}

    # ---------- служебное ----------
    def err(self, pos, msg):
        pos = pos or (1, 1)
        key = (pos, msg)
        if key in self._seen:
            return
        self._seen.add(key)
        self.errors.append(Diagnostic(pos[0], pos[1], msg, "semantic"))

    def find(self, name):
        for sc in reversed(self.scopes):
            if name in sc:
                return sc[name]
        return None

    def expect(self, t, want, pos, what):
        if unify(t, want, pos):
            return True
        self.err(pos, f"{what}: ожидался {want.name}, получен {show(t)}")
        return False

    def set_ctx(self, name, allowed, hint):
        self.ctx_name, self.allowed, self.ctx_hint = name, allowed, hint

    # ---------- модуль ----------
    def check_module(self, module):
        for it in module.items:
            if isinstance(it, (Function, Formula)):
                self.register(it)
        for it in module.items:
            if isinstance(it, Function):
                self.check_function(it)
            elif isinstance(it, Formula):
                self.check_formula(it)

    def register(self, it):
        prev = self.funcs.get(it.name) or self.formulas.get(it.name)
        if prev is not None:
            what = "функцией" if prev.node.__class__ is Function else "формулой"
            p = prev.node.pos
            self.err(it.pos, f"повторное определение `{it.name}`: имя уже занято {what} "
                             f"(строка {p[0]}:{p[1]}); имена функций и формул уникальны в модуле")
            return
        params = [from_name(p.type) for p in it.params]
        if isinstance(it, Function):
            self.funcs[it.name] = Sig(it, params, [from_name(r.type) for r in it.returns])
        else:
            self.formulas[it.name] = Sig(it, params, [])

    # ---------- таблица символов функции ----------
    def add_sym(self, sym, pos):
        first = self.scopes[0].get(sym.name)
        if first is not None:
            self.err(pos, f"повторное объявление `{sym.name}` "
                          f"(первое объявление в {first.pos[0]}:{first.pos[1]}): имена параметров, "
                          f"возвращаемых и локальных переменных уникальны в функции")
            return False
        self.scopes[0][sym.name] = sym
        self.symbols.append(sym)
        return True

    def declare_def(self, vd, kind):
        ty = from_name(vd.type)
        vd.ty = ty
        how = "parameter" if kind == "param" else "returns"
        self.add_sym(Symbol(vd.name, kind, ty, vd.pos, how, True), vd.pos)

    def declare_local(self, u):
        if u.type:
            ty, annotated = from_name(u.type), True
        else:
            ty, annotated = TVar(u.name, u.pos), False
        u.ty = ty
        self.add_sym(Symbol(u.name, "local", ty, u.pos, "uses", annotated), u.pos)

    def begin(self):
        self.scopes, self.symbols = [{}], []

    def collect_first_assign(self, node, out):
        """Позиции первых присваиваний (для сообщения 'использовано до присваивания')."""
        if isinstance(node, list):
            for x in node:
                self.collect_first_assign(x, out)
        elif isinstance(node, Node):
            if type(node).__name__ == "Assign":
                for t in node.targets:
                    out.setdefault(t.name, t.pos)
            for f in node._fields:
                self.collect_first_assign(getattr(node, f), out)

    def check_function(self, fn):
        self.begin()
        self.first_assign = {}
        self.collect_first_assign(fn.body, self.first_assign)
        for p in fn.params:
            self.declare_def(p, "param")
        for r in fn.returns:
            self.declare_def(r, "return")
        for u in fn.uses:
            self.declare_local(u)
        self.set_ctx("requires", {"param"}, "только параметры")
        if fn.requires is not None:
            self.cond(fn.requires, "requires")
        self.set_ctx("ensures", {"param", "return"}, "параметры и возвращаемые значения")
        if fn.ensures is not None:
            self.cond(fn.ensures, "ensures")
        self.set_ctx("тело функции", {"param", "return", "local"}, "")
        self.stmt(fn.body)
        self.finish(fn)

    def check_formula(self, f):
        self.begin()
        self.first_assign = {}
        for p in f.params:
            self.declare_def(p, "param")
        self.set_ctx("тело формулы", {"param"}, "только параметры формулы")
        self.cond(f.body, "тело формулы")
        self.finish(f)

    def finish(self, node):
        for s in self.symbols:
            if s.kind == "local" and isinstance(prune(s.ty), TVar):
                self.err(s.pos, f"не удалось вывести тип локальной переменной `{s.name}`: нет "
                                f"присваиваний, определяющих тип, а контекст использования его не задаёт "
                                f"(задайте тип явно: `uses {s.name}: int`)")
        self.finalize(node)
        node.sym = [s.to_dict() for s in self.symbols]

    def finalize(self, n):
        """Заменяет объекты типов в node.ty на строки."""
        if isinstance(n, list):
            for x in n:
                self.finalize(x)
        elif isinstance(n, Node):
            if n.ty is not None:
                n.ty = type_str(n.ty)
            for f in n._fields:
                self.finalize(getattr(n, f))

    # ---------- операторы ----------
    def stmt(self, n):
        k = type(n).__name__
        if k == "Block":
            for s in n.statements:
                self.stmt(s)
        elif k == "Assign":
            self.assign(n)
        elif k == "ArrayAssign":
            self.array_assign(n)
        elif k == "If":
            self.cond(n.cond, "условие if")
            self.stmt(n.then_branch)
            if n.else_branch is not None:
                self.stmt(n.else_branch)
        elif k == "While":
            self.cond(n.cond, "условие while")
            if n.invariant is not None:
                self.cond(n.invariant, "invariant")
            self.stmt(n.body)
        elif k in ("Assert", "Assume"):
            self.cond(n.pred, k.lower())
        else:
            raise TypeError(f"неожиданный оператор {k}")

    def write(self, tg, ty, pos):
        """Присваивание переменной tg значения типа ty (неизвестное имя = новая локальная)."""
        sym = self.find(tg.name)
        if sym is None:
            tv = TVar(tg.name, tg.pos)
            unify(tv, ty, tg.pos)
            sym = Symbol(tg.name, "local", tv, tg.pos, "assignment", False)
            self.scopes[0][tg.name] = sym
            self.symbols.append(sym)
            tg.ty = tv
            return
        tg.ty = sym.ty
        if sym.kind == "param":
            self.err(tg.pos, f"параметр `{tg.name}` доступен только для чтения: "
                             f"присваивание параметру запрещено")
            return
        if not unify(sym.ty, ty, tg.pos):
            self.err(pos, f"несовместимые типы: `{tg.name}` имеет тип {show(sym.ty)}, "
                          f"а присваивается значение типа {show(ty)}")

    def assign(self, n):
        targets, val = n.targets, n.value
        if len(targets) == 1 and type(val).__name__ != "Call":
            t = self.expr(val)
            self.write(targets[0], t, startpos(val))
            return
        rets = self.check_call(val)
        if rets is None:
            val.ty = ERR
            for tg in targets:
                self.write(tg, ERR, val.pos)
        else:
            val.ty = rets[0] if len(rets) == 1 else list(rets)
            if len(rets) != len(targets):
                self.err(val.pos, f"функция `{val.name}` возвращает значений: {len(rets)}, а в левой "
                                  f"части присваивания переменных: {len(targets)}")
                for tg in targets:
                    self.write(tg, ERR, val.pos)
            else:
                for tg, rt in zip(targets, rets):
                    self.write(tg, rt, val.pos)
        seen = {}
        for tg in targets:
            if tg.name in seen:
                self.err(tg.pos, f"переменная `{tg.name}` присваивается дважды в одном кортеже")
            seen.setdefault(tg.name, tg.pos)

    def array_assign(self, n):
        tgt = n.target                      # Index(base, index)
        self.expect(self.expr(tgt.index), INT, startpos(tgt.index), "индекс массива")
        vt = self.expr(n.value)
        self.expect(vt, INT, startpos(n.value), "значение элемента массива")
        tgt.ty = INT
        base = tgt.base
        if type(base).__name__ != "Var":
            self.expr(base)
            self.err(startpos(base), "обновление вложенного элемента (`a[i][j] = v`) не поддерживается: "
                                     "в Funny нет массивов массивов, элемент массива имеет тип int")
            return
        sym = self.find(base.name)
        if sym is None:
            self.err(base.pos, f"неизвестный идентификатор `{base.name}`: массив не объявлен "
                               f"(объявите `uses {base.name}: int[]`)")
            base.ty = ERR
            return
        base.ty = sym.ty
        if sym.kind == "param":
            self.err(base.pos, f"параметр `{base.name}` доступен только для чтения: элемент массива-параметра "
                               f"изменять нельзя (скопируйте: `b = {base.name}; b[i] = v;`)")
            return
        self.expect(sym.ty, ARR, base.pos, f"обновляемая переменная `{base.name}`")

    # ---------- выражения ----------
    def expr(self, n):
        t = self._expr(n)
        n.ty = t
        return t

    def read(self, n):
        sym = self.find(n.name)
        if sym is None:
            fa = self.first_assign.get(n.name)
            if fa and self.ctx_name == "тело функции":
                self.err(n.pos, f"переменная `{n.name}` используется до первого присваивания "
                                f"(первое присваивание в {fa[0]}:{fa[1]})")
            else:
                self.err(n.pos, f"неизвестный идентификатор `{n.name}`: переменная не объявлена "
                                f"(локальные вводятся в `uses` или первым присваиванием)")
            return ERR
        if sym.kind != "quant" and sym.kind not in self.allowed:
            self.err(n.pos, f"`{n.name}` ({KIND_RU[sym.kind]}) недоступна в {self.ctx_name}: "
                            f"допустимы {self.ctx_hint}")
            return ERR
        return sym.ty

    def _expr(self, n):
        k = type(n).__name__
        if k == "Num":
            return INT
        if k == "Var":
            return self.read(n)
        if k == "Unary":
            self.expect(self.expr(n.operand), INT, startpos(n.operand), "операнд унарного `-`")
            return INT
        if k == "BinOp":
            lt, rt = self.expr(n.left), self.expr(n.right)
            self.expect(lt, INT, startpos(n.left), f"операнд `{n.op}`")
            self.expect(rt, INT, startpos(n.right), f"операнд `{n.op}`")
            return INT
        if k == "Index":
            bt = self.expr(n.base)
            self.expect(bt, ARR, startpos(n.base), "индексируемое выражение")
            self.expect(self.expr(n.index), INT, startpos(n.index), "индекс массива")
            return INT
        if k == "Call":
            rets = self.check_call(n)
            if rets is None:
                return ERR
            if len(rets) != 1:
                self.err(n.pos, f"функция `{n.name}` возвращает значений: {len(rets)}; многозначный вызов "
                                f"допустим только в присваивании кортежа (`a, b = {n.name}(...)`), "
                                f"но не внутри выражения")
                return ERR
            return rets[0]
        raise TypeError(f"неожиданное выражение {k}")

    def check_args(self, n, sig, ats, what):
        if len(ats) != len(sig.params):
            self.err(n.pos, f"{what} `{n.name}` ожидает аргументов: {len(sig.params)}, передано: {len(ats)}")
            return
        for i, (at, pt) in enumerate(zip(ats, sig.params), 1):
            self.expect(at, pt, startpos(n.args[i - 1]), f"аргумент {i} {what} `{n.name}`")

    def check_call(self, n):
        """Возвращает список типов результатов или None, если функция не найдена."""
        ats = [self.expr(a) for a in n.args]
        if n.name == "length":
            if len(ats) != 1:
                self.err(n.pos, f"встроенная функция `length` принимает ровно один аргумент (int[]), "
                                f"передано: {len(ats)}")
            else:
                self.expect(ats[0], ARR, startpos(n.args[0]), "аргумент `length`")
            return [INT]
        sig = self.funcs.get(n.name)
        if sig is None:
            if n.name in self.formulas:
                self.err(n.pos, f"`{n.name}` - формула, а не функция: в выражении её вызвать нельзя "
                                f"(формулы используются только в предикатах)")
            else:
                self.err(n.pos, f"неизвестная функция `{n.name}`")
            return None
        self.check_args(n, sig, ats, "функции")
        return list(sig.returns)

    # ---------- условия и предикаты ----------
    def cond(self, n, what):
        k = type(n).__name__
        if k == "BoolLit":
            pass
        elif k == "Compare":
            lt, rt = self.expr(n.left), self.expr(n.right)
            if n.op in ("==", "!="):
                if not unify(lt, rt, n.pos):
                    self.err(n.pos, f"нельзя сравнивать значения разных типов: {show(lt)} и {show(rt)}")
            else:
                self.expect(lt, INT, startpos(n.left), f"операнд `{n.op}`")
                self.expect(rt, INT, startpos(n.right), f"операнд `{n.op}`")
        elif k == "Not":
            self.cond(n.operand, what)
        elif k == "Logic":
            self.cond(n.left, what)
            self.cond(n.right, what)
        elif k == "Quantifier":
            self.quantifier(n, what)
        elif k == "FormulaRef":
            self.formula_ref(n)
        elif k == "ExprCond":
            t = self.expr(n.expr)
            if prune(t) is not ERR:
                self.err(n.pos, f"{what}: ожидалось логическое выражение (сравнение, `true`/`false`, "
                                f"`not`/`and`/`or`), получено выражение типа {show(t)}")
        else:
            raise TypeError(f"неожиданное условие {k}")
        n.ty = BOOL

    def quantifier(self, n, what):
        v = n.var
        prev = self.find(v.name)
        if prev is not None and (prev.kind == "quant" or prev.kind in self.allowed):
            self.err(v.pos, f"имя `{v.name}` квантора уже используется в этой области "
                            f"(объявлено в {prev.pos[0]}:{prev.pos[1]}): имена в области должны быть уникальны")
        ty = from_name(v.type)
        v.ty = ty
        self.scopes.append({v.name: Symbol(v.name, "quant", ty, v.pos, "quantifier", True)})
        self.cond(n.body, what)
        self.scopes.pop()

    def formula_ref(self, n):
        ats = [self.expr(a) for a in n.args]
        sig = self.formulas.get(n.name)
        if sig is None:
            if n.name in self.funcs:
                self.err(n.pos, f"`{n.name}` - функция, а не формула: как предикат её использовать нельзя "
                                f"(формулы определяются через `=>`)")
            else:
                self.err(n.pos, f"неизвестная формула `{n.name}`")
            return
        self.check_args(n, sig, ats, "формулы")
