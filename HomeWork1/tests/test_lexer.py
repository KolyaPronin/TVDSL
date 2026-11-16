import random
import string
import unittest

from lexer import build
from lexer.dfa import nfa_to_dfa
from lexer.runner import accepts, tokenize
from lexer.export import save_json, load_json
from lexer.spec import TOKENS, TOKEN_NAMES, SKIP
from tests.cases import run_all

MINI, RAW, NFA, STATS = build()


class TestCases(unittest.TestCase):
    def test_all_cases(self):
        for kind, s, exp, got, ok in run_all(MINI):
            with self.subTest(kind=kind, input=s):
                self.assertEqual(got, exp)


class TestAutomaton(unittest.TestCase):
    def test_minimization_shrinks(self):
        self.assertLess(STATS["min_states"], STATS["dfa_states"])

    def test_trap(self):
        t = MINI.trap
        self.assertNotIn(t, MINI.accept)
        self.assertEqual(set(MINI.trans[t]), {t})
        self.assertEqual(sum(1 for s in range(MINI.size())
                             if s not in MINI.accept and set(MINI.trans[s]) == {s}), 1)

    def test_complete_table(self):
        for row in MINI.trans:
            self.assertEqual(len(row), 128)
            self.assertTrue(all(0 <= x < MINI.size() for x in row))

    def test_empty_not_accepted_start(self):
        self.assertNotIn(MINI.start, MINI.accept)

    def test_equivalence_raw_vs_min(self):
        rnd = random.Random(42)
        pool = "abz_019 \t\r\n()[]{},;+-*/=!<>."
        for _ in range(5000):
            s = "".join(rnd.choice(pool) for _ in range(rnd.randint(0, 8)))
            self.assertEqual(accepts(RAW, s), accepts(MINI, s), repr(s))
        for w in ("function", "while", "//x", "00", "==", "!="):
            self.assertEqual(accepts(RAW, w), accepts(MINI, w))

    def test_every_ascii_char(self):
        """Покрытие алфавита: какие одиночные символы дают токен, какие - ошибку."""
        valid = set(string.ascii_letters + string.digits + "_ \t\r\n()[]{},;+-*/=<>")
        for code in range(128):
            ch = chr(code)
            toks = tokenize(MINI, ch, keep_skip=True)
            self.assertEqual(len(toks), 1, repr(ch))
            if ch in valid:
                self.assertNotEqual(toks[0].name, "ERROR", repr(ch))
            else:
                self.assertEqual(toks[0].name, "ERROR", repr(ch))

    def test_non_ascii_goes_to_trap(self):
        for ch in "яé€\u00ff\u0080\U0001F600":
            self.assertIsNone(accepts(MINI, ch))
            self.assertEqual(tokenize(MINI, ch)[0].name, "ERROR")

    def test_export_roundtrip(self):
        import os, tempfile
        p = os.path.join(tempfile.mkdtemp(), "dfa.json")
        save_json(MINI, p)
        d = load_json(p)
        self.assertEqual(d.trans, MINI.trans)
        self.assertEqual(d.accept, MINI.accept)
        self.assertEqual((d.start, d.trap, d.skip), (MINI.start, MINI.trap, MINI.skip))


if __name__ == "__main__":
    unittest.main()
