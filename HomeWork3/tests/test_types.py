import random
import unittest

from funny_parser import desugar, parse_source, to_dict
from funny_parser.nodes import Node
from funny_types import check_source
from funny_types.types import INT, ARR, TVar, prune, unify, show
from tests.cases import run_all, course_files, read, COURSE_SEMANTIC_BAD, COURSE_SYNTAX_BAD, COURSE_INCONSISTENT

EXPR_CLASSES = {"Num", "Var", "Index", "Call", "Unary", "BinOp", "BoolLit", "Compare", "Not",
                "Logic", "Quantifier", "FormulaRef", "ExprCond"}


def ok(src):
    r = check_source(src)
    assert not r.errors, r.errors
    return r.module


def symtab(src, fn=0):
    return {s["name"]: s for s in ok(src).items[fn].sym}


def walk(n, f):
    if isinstance(n, list):
        for x in n:
            walk(x, f)
    elif isinstance(n, Node):
        f(n)
        for fld in n._fields:
            walk(getattr(n, fld), f)


def untyped_exprs(module):
    bad = []
    walk(module, lambda n: bad.append(n) if type(n).__name__ in EXPR_CLASSES
         and n.ty in (None, "?", "error") else None)
    return bad


class TestUnify(unittest.TestCase):
    def test_binding_and_conflict(self):
        v = TVar("t", (1, 1))
        self.assertTrue(unify(v, INT, (2, 3)))
        self.assertIs(prune(v), INT)
        self.assertFalse(unify(v, ARR, (4, 4)))
        self.assertEqual(show(v), "int (выведен в 2:3)")

    def test_alias_chain(self):
        a, b = TVar("a", (1, 1)), TVar("b", (1, 1))
        self.assertTrue(unify(a, b, (1, 2)))
        self.assertTrue(unify(b, ARR, (1, 3)))
        self.assertIs(prune(a), ARR)

    def test_prims(self):
        self.assertTrue(unify(INT, INT, None))
        self.assertFalse(unify(INT, ARR, None))


class TestAnnotatedAST(unittest.TestCase):
    def test_hand_written_expected_tree(self):
        m = ok("f(x:int) returns r:int { r = x + 1; }")
        expected = {
            "node": "Module", "items": [{
                "node": "Function", "name": "f",
                "params": [{"node": "VarDef", "name": "x", "type": "int", "ty": "int"}],
                "requires": None,
                "returns": [{"node": "VarDef", "name": "r", "type": "int", "ty": "int"}],
                "ensures": None, "uses": [],
                "body": {"node": "Block", "statements": [{
                    "node": "Assign",
                    "targets": [{"node": "Var", "name": "r", "ty": "int"}],
                    "value": {"node": "BinOp", "op": "+", "ty": "int",
                              "left": {"node": "Var", "name": "x", "ty": "int"},
                              "right": {"node": "Num", "value": 1, "ty": "int"}}}]},
                "symbols": [
                    {"name": "x", "kind": "param", "ty": "int", "declared_at": [1, 3],
                     "declared_by": "parameter", "annotated": True},
                    {"name": "r", "kind": "return", "ty": "int", "declared_at": [1, 18],
                     "declared_by": "returns", "annotated": True}]}]}
        self.assertEqual(to_dict(m, with_types=True), expected)

    def test_types_of_expressions(self):
        m = ok("g(x:int) returns y:int, z:int { y = x; z = x; }\n"
               "f(a:int[]) returns r:int { x, y = g(a[0]); r = length(a) + x; if (x < y) r = 0; }")
        f = m.items[1]
        tup, add = f.body.statements[0], f.body.statements[1]
        self.assertEqual(tup.value.ty, "(int, int)")          # многозначный вызов
        self.assertEqual(tup.value.args[0].ty, "int")          # a[0]
        self.assertEqual(add.value.left.ty, "int")             # length(a)
        self.assertEqual(f.body.statements[2].cond.ty, "bool")  # сравнение
        self.assertEqual(f.params[0].ty, "int[]")

    def test_all_expression_nodes_typed_in_good_programs(self):
        for name in course_files():
            if name in COURSE_SEMANTIC_BAD or name in COURSE_SYNTAX_BAD or name in COURSE_INCONSISTENT:
                continue
            with self.subTest(name):
                r = check_source(read(f"examples/course/{name}.funny"))
                self.assertFalse(r.errors)
                self.assertEqual(untyped_exprs(r.module), [])
        for rel in ("examples/inference.fn", "examples/types_ok.fn"):
            r = check_source(read(rel))
            self.assertFalse(r.errors, rel)
            self.assertEqual(untyped_exprs(r.module), [])


class TestSymbolTables(unittest.TestCase):
    def test_kinds_and_declaration_sites(self):
        t = symtab("f(a:int[]) returns r:int uses u:int, w {\n  w = a;\n  i = 0;\n  r = i;\n}")
        self.assertEqual((t["a"]["kind"], t["a"]["ty"], t["a"]["declared_by"]), ("param", "int[]", "parameter"))
        self.assertEqual((t["r"]["kind"], t["r"]["declared_by"]), ("return", "returns"))
        self.assertEqual((t["u"]["ty"], t["u"]["annotated"], t["u"]["declared_by"]), ("int", True, "uses"))
        self.assertEqual((t["w"]["ty"], t["w"]["annotated"]), ("int[]", False))
        self.assertEqual((t["i"]["declared_by"], t["i"]["declared_at"]), ("assignment", [3, 3]))

    def test_inference_cases(self):
        self.assertEqual(symtab("f() returns r:int uses t { t = 1; t = t + 2; r = t; }")["t"]["ty"], "int")
        self.assertEqual(symtab("f(a:int[]) returns r:int uses t { t = a; t[0] = 1; r = t[0]; }")["t"]["ty"], "int[]")
        self.assertEqual(symtab("f() returns r:int uses t { r = t + 1; t = 2; }")["t"]["ty"], "int")
        t = symtab("f() returns r:int uses x, y { x = y; y = 1; r = x; }")
        self.assertEqual((t["x"]["ty"], t["y"]["ty"]), ("int", "int"))
        self.assertEqual(symtab("f(a:int[]) returns r:int uses t { r = length(t); }")["t"]["ty"], "int[]")

    def test_two_functions_have_separate_scopes(self):
        m = ok("f() returns r:int { x = 1; r = x; }\ng(a:int[]) returns r:int { x = a; r = 0; }")
        self.assertEqual({s["name"]: s["ty"] for s in m.items[0].sym}["x"], "int")
        self.assertEqual({s["name"]: s["ty"] for s in m.items[1].sym}["x"], "int[]")

    def test_formula_symbols(self):
        m = ok("p(x:int, a:int[]) => forall(k:int | a[k] > x);")
        self.assertEqual([(s["name"], s["ty"]) for s in m.items[0].sym], [("x", "int"), ("a", "int[]")])


class TestDesugarKeepsTypes(unittest.TestCase):
    def test_set_call_is_typed(self):
        m = desugar(ok("f(a:int[]) returns b:int[] { b = a; b[0] = 42; }"))
        assign = m.items[0].body.statements[1]
        self.assertEqual(assign.targets[0].ty, "int[]")
        self.assertEqual(assign.value.name, "set")
        self.assertEqual(assign.value.ty, "int[]")
        self.assertEqual([a.ty for a in assign.value.args], ["int[]", "int", "int"])


class TestDiagnostics(unittest.TestCase):
    def test_no_duplicate_cascades(self):
        r = check_source("f() returns r:int {\n    r = x + 1;\n}")
        self.assertEqual(len(r.errors), 1)
        r = check_source("g() returns a:int, b:int { a = 1; b = 2; }\nf() returns r:int { r = g() + 1; r = r; }")
        self.assertEqual(len(r.errors), 1)

    def test_same_name_twice_reports_each_use(self):
        r = check_source("f() returns r:int {\n    r = y;\n    r = y + 1;\n}")
        self.assertEqual([(e.line, e.col) for e in r.errors], [(2, 9), (3, 9)])

    def test_every_error_has_position_kind_and_text(self):
        for kind, name, exp, got, good in run_all():
            if kind == "negative":
                self.assertTrue(all(isinstance(g[0], int) and g[1] >= 1 and g[2] for g in got), name)

    def test_syntax_errors_skip_semantics(self):
        r = check_source("f() returns r:int { r = ; x = y; }")
        self.assertFalse(r.checked)
        self.assertEqual({e.kind for e in r.errors}, {"syntax"})

    def test_semantic_errors_have_kind(self):
        r = check_source("f() returns r:int { r = y; }")
        self.assertTrue(r.checked)
        self.assertEqual({e.kind for e in r.errors}, {"semantic"})

    def test_crlf_positions(self):
        r = check_source("f() returns r:int {\r\n\tr = y;\r\n}")
        self.assertEqual([(e.line, e.col) for e in r.errors], [(2, 6)])


class TestCases(unittest.TestCase):
    def test_all_cases(self):
        for kind, name, exp, got, good in run_all():
            with self.subTest(kind=kind, name=name):
                self.assertTrue(good, f"ожидалось {exp}, получено {got}")

    def test_hw2_parser_behaviour_unchanged_by_default(self):
        # без lenient_conditions `if (r)` по-прежнему синтаксическая ошибка парсера (как в HW2)
        r = parse_source("f() returns r:int { if (r) r = 1; }")
        self.assertTrue(r.errors and "оператор сравнения" in r.errors[0].message)


# ---------- генератор случайных программ ----------
PRELUDE = ("g(x:int) returns y:int { y = x; }\n"
           "h(a:int[]) returns p:int, q:int[] { p = 1; q = a; }\n"
           "pos(x:int) => x > 0;\n")
VARS = ["a", "b", "x", "y", "t", "r"]


def rexpr(rnd, d=0):
    c = rnd.randrange(8 if d < 3 else 3)
    v = rnd.choice(VARS)
    return [lambda: str(rnd.randrange(5)), lambda: v, lambda: f"length({v})",
            lambda: f"{v}[{rexpr(rnd, d + 1)}]", lambda: f"g({rexpr(rnd, d + 1)})",
            lambda: f"({rexpr(rnd, d + 1)} {rnd.choice('+-*/')} {rexpr(rnd, d + 1)})",
            lambda: f"-{rexpr(rnd, d + 1)}", lambda: f"h({v})"][c]()


def rcond(rnd, d=0):
    c = rnd.randrange(6 if d < 2 else 2)
    return [lambda: f"{rexpr(rnd, 2)} {rnd.choice(['==', '<', '>=', '!='])} {rexpr(rnd, 2)}",
            lambda: "true", lambda: f"pos({rexpr(rnd, 2)})", lambda: f"not {rcond(rnd, d + 1)}",
            lambda: f"{rcond(rnd, d + 1)} and {rcond(rnd, d + 1)}",
            lambda: f"{rexpr(rnd, 2)}"][c]()


def rstmt(rnd, d=0):
    c = rnd.randrange(7 if d < 2 else 3)
    v, w = rnd.choice(VARS), rnd.choice(VARS)
    return [lambda: f"{v} = {rexpr(rnd)};", lambda: f"{v}[{rexpr(rnd, 2)}] = {rexpr(rnd, 2)};",
            lambda: f"{v}, {w} = h({rexpr(rnd, 2)});",
            lambda: f"if ({rcond(rnd)}) {rstmt(rnd, d + 1)} else {rstmt(rnd, d + 1)}",
            lambda: f"while ({rcond(rnd)}) invariant {rcond(rnd)} {{ {rstmt(rnd, d + 1)} }}",
            lambda: f"assert {rcond(rnd)};",
            lambda: f"{{ {rstmt(rnd, d + 1)} {rstmt(rnd, d + 1)} }}"][c]()


# ---------- генератор заведомо корректных по типам программ ----------
def wint(rnd, d=0):
    c = rnd.randrange(9 if d < 3 else 4)
    arr = rnd.choice(["a", "b"])
    return [lambda: str(rnd.randrange(5)), lambda: rnd.choice(["x", "r", "t"]),
            lambda: f"length({arr})", lambda: f"{arr}[0]",
            lambda: f"{arr}[{wint(rnd, d + 1)}]", lambda: f"g({wint(rnd, d + 1)})",
            lambda: f"({wint(rnd, d + 1)} {rnd.choice('+-*/')} {wint(rnd, d + 1)})",
            lambda: f"-{wint(rnd, d + 1)}", lambda: f"length({arr}) - 1"][c]()


def wcond(rnd, d=0, pred=False):
    """pred=True: предикат (assert/invariant) - там допустимы формулы; в условиях if/while - нет."""
    c = rnd.randrange(7 if d < 2 else 3)
    sub = lambda: wcond(rnd, d + 1, pred)
    return [lambda: f"{wint(rnd, 2)} {rnd.choice(['==', '!=', '<', '<=', '>', '>='])} {wint(rnd, 2)}",
            lambda: "true", lambda: "a == b",
            lambda: f"pos({wint(rnd, 2)})" if pred else "x > 0",
            lambda: f"not {sub()}", lambda: f"{sub()} and {sub()}", lambda: f"{sub()} or {sub()}"][c]()


def wstmt(rnd, d=0):
    c = rnd.randrange(9 if d < 2 else 4)
    return [lambda: f"r = {wint(rnd)};", lambda: f"t = {wint(rnd)};", lambda: f"b[{wint(rnd, 2)}] = {wint(rnd, 2)};",
            lambda: "b = a;", lambda: f"t, b = h(a);",
            lambda: f"if ({wcond(rnd)}) {wstmt(rnd, d + 1)} else {wstmt(rnd, d + 1)}",
            lambda: f"while ({wcond(rnd)}) invariant {wcond(rnd, 0, True)} {{ {wstmt(rnd, d + 1)} }}",
            lambda: f"assert {wcond(rnd, 0, True)};",
            lambda: f"{{ {wstmt(rnd, d + 1)} {wstmt(rnd, d + 1)} }}"][c]()


class TestRobustness(unittest.TestCase):
    def test_random_programs(self):
        rnd = random.Random(2024)
        clean = errored = 0
        for _ in range(1500):
            body = " ".join(rstmt(rnd) for _ in range(rnd.randint(1, 5)))
            src = PRELUDE + f"f(a:int[], x:int) returns r:int, b:int[] uses t {{ {body} }}"
            res = check_source(src)
            again = check_source(src)
            self.assertEqual([(e.line, e.col, e.message) for e in res.errors],
                             [(e.line, e.col, e.message) for e in again.errors])   # детерминирован
            for e in res.errors:
                self.assertTrue(e.line >= 1 and e.col >= 1 and e.message)
            if res.errors:
                errored += 1
            else:
                clean += 1
                self.assertEqual(untyped_exprs(res.module), [], src)
        self.assertGreater(errored, 200)    # генератор действительно даёт много некорректных программ

    def test_well_typed_programs_are_accepted(self):
        """Все программы, корректные по типам по построению, должны приниматься и быть полностью типизированы."""
        rnd = random.Random(99)
        for _ in range(1500):
            body = " ".join(wstmt(rnd) for _ in range(rnd.randint(1, 6)))
            src = PRELUDE + f"f(a:int[], x:int) returns r:int, b:int[] uses t {{ t = 0; {body} }}"
            res = check_source(src)
            self.assertEqual(res.errors, [], src)
            self.assertEqual(untyped_exprs(res.module), [], src)

    def test_random_token_noise_never_crashes(self):
        rnd = random.Random(5)
        pool = ("f ( ) returns r : int int[] { } = 1 ; if else while a [ ] , requires ensures uses forall "
                "| and or not -> => + - * / == < > invariant assert assume true false length x y # "
                "→ // c\n").split(" ")
        for _ in range(3000):
            src = " ".join(rnd.choice(pool) for _ in range(rnd.randint(0, 30)))
            r = check_source(src)
            for e in r.errors:
                self.assertTrue(e.line >= 1 and e.col >= 1)

    def test_deep_nesting(self):
        r = check_source("f() returns r:int { r = " + "(" * 3000 + "1" + ")" * 3000 + "; }")
        self.assertTrue(r.errors or r.module)


if __name__ == "__main__":
    unittest.main()
