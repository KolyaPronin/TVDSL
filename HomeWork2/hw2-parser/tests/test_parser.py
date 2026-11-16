import random
import unittest

from funny_parser import parse_source, desugar, to_dict
from funny_parser.nodes import *
from lexer import get_dfa
from lexer.runner import tokenize
from tests.cases import run_all


def ok(src, **kw):
    r = parse_source(src, **kw)
    assert not r.errors, r.errors
    return r.module


def body(stmt_src):
    return ok(f"f() returns r: int {{ {stmt_src} }}").items[0].body.statements


def expr(src):
    return body(f"r = {src};")[0].value


def cond(src):
    return body(f"if ({src}) r = 1;")[0].cond


def pred(src):
    return ok(f"f() requires {src} returns r: int {{ }}").items[0].requires


a, b, c, d, e, i, j, n = (Var(x) for x in "abcdeijn")


def cmp(op, l, r):
    return Compare(op, l, r)


class TestExpressions(unittest.TestCase):
    def test_precedence(self):
        self.assertEqual(expr("1 + 2 * 3"), BinOp("+", Num(1), BinOp("*", Num(2), Num(3))))

    def test_left_assoc(self):
        self.assertEqual(expr("10 - 4 - 3"), BinOp("-", BinOp("-", Num(10), Num(4)), Num(3)))
        self.assertEqual(expr("8 / 4 / 2"), BinOp("/", BinOp("/", Num(8), Num(4)), Num(2)))

    def test_unary_minus(self):
        self.assertEqual(expr("-a * b"), BinOp("*", Unary("-", a), b))
        self.assertEqual(expr("--1"), Unary("-", Unary("-", Num(1))))

    def test_parens(self):
        self.assertEqual(expr("(1 + 2) * 3"), BinOp("*", BinOp("+", Num(1), Num(2)), Num(3)))

    def test_array_call_length(self):
        self.assertEqual(expr("a[i + 1] * f(a, 2)"),
                         BinOp("*", Index(a, BinOp("+", i, Num(1))), Call("f", [a, Num(2)])))
        self.assertEqual(expr("length(a) - 1"), BinOp("-", Call("length", [a]), Num(1)))
        self.assertEqual(expr("a[i][j]"), Index(Index(a, i), j))


class TestConditions(unittest.TestCase):
    def test_precedence_and_implication(self):
        # not > and > or > ->, импликация правоассоциативна
        got = cond("not a > 1 and b > 2 or c > 3 -> d > 4 -> e > 5")
        want = Logic("->",
                     Logic("or", Logic("and", Not(cmp(">", a, Num(1))), cmp(">", b, Num(2))),
                           cmp(">", c, Num(3))),
                     Logic("->", cmp(">", d, Num(4)), cmp(">", e, Num(5))))
        self.assertEqual(got, want)

    def test_paren_expr_vs_paren_cond(self):
        self.assertEqual(cond("(a + 1) > 2"), cmp(">", BinOp("+", a, Num(1)), Num(2)))
        self.assertEqual(cond("(a > 1 or b > 2) and c > 3"),
                         Logic("and", Logic("or", cmp(">", a, Num(1)), cmp(">", b, Num(2))),
                               cmp(">", c, Num(3))))
        self.assertEqual(cond("((a + 1) * 2 > 3)"),
                         cmp(">", BinOp("*", BinOp("+", a, Num(1)), Num(2)), Num(3)))

    def test_all_comparisons(self):
        for op in ("==", "!=", "<", "<=", ">", ">="):
            self.assertEqual(cond(f"a {op} b"), cmp(op, a, b))

    def test_bool_literals(self):
        self.assertEqual(cond("true and not false"), Logic("and", BoolLit(True), Not(BoolLit(False))))


class TestPredicates(unittest.TestCase):
    def test_formula_ref(self):
        self.assertEqual(pred("sorted(a, n) and n > 0"),
                         Logic("and", FormulaRef("sorted", [a, n]), cmp(">", n, Num(0))))

    def test_call_in_comparison_is_not_formula(self):
        self.assertEqual(pred("f(a) > 1"), cmp(">", Call("f", [a]), Num(1)))

    def test_quantifiers(self):
        self.assertEqual(pred("forall(i: int | a[i] > 0)"),
                         Quantifier("forall", VarDef("i", "int"), cmp(">", Index(a, i), Num(0))))
        self.assertEqual(pred("forall(i: int | exists(j: int | a[j] == i) or i < 0)"),
                         Quantifier("forall", VarDef("i", "int"),
                                    Logic("or",
                                          Quantifier("exists", VarDef("j", "int"),
                                                     cmp("==", Index(a, j), i)),
                                          cmp("<", i, Num(0)))))

    def test_implication_in_predicate_default(self):
        # в EBNF спецификации '->' в предикатах нет, но пример курса step12 её использует
        self.assertEqual(pred("a > 1 -> b > 1 -> c > 1"),
                         Logic("->", cmp(">", a, Num(1)),
                               Logic("->", cmp(">", b, Num(1)), cmp(">", c, Num(1)))))

    def test_strict_mode_forbids_implication_in_predicate(self):
        r = parse_source("f() requires a > 1 -> b > 1 returns r: int { }", strict_predicates=True)
        self.assertTrue(r.errors)
        self.assertIn("'returns'", r.errors[0].message)

    def test_unicode_arrow(self):
        self.assertEqual(cond("a > 1 \u2192 b > 1"), Logic("->", cmp(">", a, Num(1)), cmp(">", b, Num(1))))


class TestStatements(unittest.TestCase):
    def test_dangling_else_binds_to_nearest_if(self):
        s = body("if (a > 1) if (b > 1) r = 1; else r = 2;")[0]
        inner = If(cmp(">", b, Num(1)), Assign([Var("r")], Num(1)), Assign([Var("r")], Num(2)))
        self.assertEqual(s, If(cmp(">", a, Num(1)), inner, None))

    def test_while_invariant_default_none(self):
        s = body("while (i < n) { i = i + 1; }")[0]
        self.assertEqual(s, While(cmp("<", i, n), None,
                                  Block([Assign([i], BinOp("+", i, Num(1)))])))

    def test_assert_assume_tuple(self):
        st = body("assert a > 1; assume true; x, y = g(1);")
        self.assertEqual(st[0], Assert(cmp(">", a, Num(1))))
        self.assertEqual(st[1], Assume(BoolLit(True)))
        self.assertEqual(st[2], Assign([Var("x"), Var("y")], Call("g", [Num(1)])))

    def test_array_assign_ast(self):
        self.assertEqual(body("a[i] = 1;")[0], ArrayAssign(Index(a, i), Num(1)))


class TestDesugar(unittest.TestCase):
    def test_single_index(self):
        m = desugar(ok("f() returns r: int { a[i] = 1; }"))
        self.assertEqual(m.items[0].body.statements,
                         [Assign([a], Call("set", [a, i, Num(1)]))])

    def test_nested_index_like_spec(self):
        m = desugar(ok("f() returns r: int { a[i][j] = v; }"))
        t = Var("_t1")
        v = Var("v")
        self.assertEqual(m.items[0].body.statements, [
            Assign([t], Index(a, i)),
            Assign([t], Call("set", [t, j, v])),
            Assign([a], Call("set", [a, i, t])),
        ])

    def test_original_untouched_and_branches(self):
        m = ok("f() returns r: int { if (r > 0) a[0] = 1; }")
        d = desugar(m)
        self.assertIsInstance(m.items[0].body.statements[0].then_branch, ArrayAssign)
        self.assertIsInstance(d.items[0].body.statements[0].then_branch, Assign)


class TestStructure(unittest.TestCase):
    def test_full_function(self):
        m = ok("max(a: int, b: int) requires true returns m: int ensures m >= a uses t, u: int[] { }")
        self.assertEqual(m.items[0], Function(
            "max", [VarDef("a", "int"), VarDef("b", "int")], BoolLit(True),
            [VarDef("m", "int")], cmp(">=", Var("m"), a),
            [LocalVarDef("t", None), LocalVarDef("u", "int[]")], Block([])))

    def test_optional_function_prefix_and_defaults(self):
        m1 = ok("function f() returns r: int { }")
        m2 = ok("f() returns r: int { }")
        self.assertEqual(m1, m2)
        self.assertIsNone(m2.items[0].requires)
        self.assertIsNone(m2.items[0].ensures)

    def test_formula_def(self):
        m = ok("inRange(x: int, n: int) => x >= 0 and x < n")
        self.assertEqual(m.items[0], Formula(
            "inRange", [VarDef("x", "int"), VarDef("n", "int")],
            Logic("and", cmp(">=", Var("x"), Num(0)), cmp("<", Var("x"), n))))

    def test_json_roundtrip_shape(self):
        d = to_dict(expr("1 + a"))
        self.assertEqual(d, {"node": "BinOp", "op": "+",
                             "left": {"node": "Num", "value": 1},
                             "right": {"node": "Var", "name": "a"}})


class TestPositionsAndLexer(unittest.TestCase):
    def test_token_positions_crlf(self):
        toks = tokenize(get_dfa(), "f()\r\nreturns r\r\n  : int")
        pos = {t.lexeme: (t.line, t.col) for t in toks}
        self.assertEqual(pos["f"], (1, 1))
        self.assertEqual(pos["returns"], (2, 1))
        self.assertEqual(pos["r"], (2, 9))
        self.assertEqual(pos[":"], (3, 3))
        self.assertEqual(pos["int"], (3, 5))

    def test_node_positions(self):
        m = ok("\n  f() returns r: int { }")
        self.assertEqual(m.items[0].pos, (2, 3))

    def test_error_position_with_crlf_and_tabs(self):
        r = parse_source("f() returns r: int {\r\n\tr = 1\r\n}")
        self.assertEqual([(e.line, e.col) for e in r.errors], [(3, 1)])

    def test_non_ascii_only_in_comments(self):
        ok("// комментарий €\nf() returns r: int { } // ещё")
        r = parse_source("f() returns r: int { r = 1; €")
        self.assertTrue(any(e.kind == "lexical" for e in r.errors))


def course(key):
    from tests.cases import course_source
    r = parse_source(course_source(key))
    assert not r.errors, r.errors
    return r.module


class TestCourseExamples(unittest.TestCase):
    """AST примеров из project/examples сверяется с эталоном, собранным вручную."""

    def test_nested_if_dangling_else(self):
        # if (x > y) if (x > 0) r = x; else r = y; else r = y;  - два else, каждый к своему if
        x, y, r = Var("x"), Var("y"), Var("r")
        inner = If(cmp(">", x, Num(0)), Assign([r], x), Assign([r], y))
        self.assertEqual(course("step04/good_nested_if").items, [Function(
            "choose", [VarDef("x", "int"), VarDef("y", "int")], None, [VarDef("r", "int")], None, [],
            Block([If(cmp(">", x, y), inner, Assign([r], y))]))])

    def test_formula_with_unicode_arrow_and_semicolon(self):
        k, l, r = Var("k"), Var("l"), Var("r")
        f = course("step12/good_formulas_sorted").items[0]
        self.assertEqual(f, Formula(
            "is_sorted", [VarDef("a", "int[]"), VarDef("l", "int"), VarDef("r", "int")],
            Quantifier("forall", VarDef("k", "int"),
                       Logic("->", Logic("and", cmp("<=", l, k), cmp("<=", BinOp("+", k, Num(1)), r)),
                             cmp("<=", Index(a, k), Index(a, BinOp("+", k, Num(1))))))))

    def test_invariant_arithmetic_associativity(self):
        # invariant 0 <= i and r == i * (i - 1) / 2   ->   ((i * (i - 1)) / 2)
        w = course("step10/good_invariant_sum").items[0].body.statements[2]
        r = Var("r")
        want = Logic("and", cmp("<=", Num(0), i),
                     cmp("==", r, BinOp("/", BinOp("*", i, BinOp("-", i, Num(1))), Num(2))))
        self.assertEqual(w.invariant, want)

    def test_array_sugar_desugars_to_set(self):
        m = desugar(course("step07/good_array_update_nested"))
        bvar = Var("b")
        self.assertEqual(m.items[0].body.statements, [
            Assign([bvar], a),
            Assign([bvar], Call("set", [bvar, Num(0), Num(1)])),
            Assign([bvar], Call("set", [bvar, Num(1), BinOp("+", Index(bvar, Num(0)), Num(2))])),
        ])

    def test_tuple_calls(self):
        st = course("step03/good_chain_multi").items[2].body.statements
        self.assertEqual(st[0], Assign([Var("p"), Var("q")], Call("split", [Num(9)])))

    def test_all_course_files_covered(self):
        from tests.cases import course_files
        self.assertEqual(len(course_files()), 42)

    def test_p02_example_positions(self):
        # формат из P02: FUNCTION("function",1,1) IDENT("add",1,10) LPAREN(1,13) IDENT("x",1,14) COMMA ...
        toks = tokenize(get_dfa(), "function add(x,y) returns r { r = x + y; // sum\n}")
        got = [(t.name, t.lexeme, t.line, t.col) for t in toks[:5]]
        self.assertEqual(got, [("KW_FUNCTION", "function", 1, 1), ("IDENT", "add", 1, 10),
                               ("LPAREN", "(", 1, 13), ("IDENT", "x", 1, 14), ("COMMA", ",", 1, 15)])


class TestCases(unittest.TestCase):
    def test_all_cases(self):
        for kind, name, exp, got, good in run_all():
            with self.subTest(kind=kind, name=name):
                self.assertTrue(good, f"ожидалось {exp}, получено {got}")


class TestRobustness(unittest.TestCase):
    POOL = ("f ( ) returns r : int { } = 1 ; if else while a [ ] , requires ensures uses forall "
            "| and or not -> => + - * / == < > invariant assert assume true false length function # "
            "// x\n").split(" ")

    def test_fuzz_terminates_without_exceptions(self):
        rnd = random.Random(7)
        for _ in range(4000):
            src = " ".join(rnd.choice(self.POOL) for _ in range(rnd.randint(0, 30)))
            r = parse_source(src)
            for er in r.errors:
                self.assertGreaterEqual(er.line, 1)
                self.assertGreaterEqual(er.col, 1)

    def test_fuzz_random_chars(self):
        rnd = random.Random(11)
        alphabet = "f()[]{}=;,:|+-*/<>!&é \n\t01a"
        for _ in range(2000):
            src = "".join(rnd.choice(alphabet) for _ in range(rnd.randint(0, 40)))
            parse_source(src)

    def test_deep_nesting_does_not_crash(self):
        r = parse_source("f() returns r: int { r = " + "(" * 5000 + "1" + ")" * 5000 + "; }")
        self.assertTrue(r.errors or r.module)


if __name__ == "__main__":
    unittest.main()
