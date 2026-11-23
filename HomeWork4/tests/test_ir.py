import unittest

from funny_types import check_source
from ir import allocate, lower, optimize


class IRTests(unittest.TestCase):
    def compile_function(self, body):
        result = check_source("f(n: int) returns r: int uses i: int, acc: int { " + body + " }")
        self.assertFalse(result.errors, result.errors)
        return lower(result.module)[0]

    def test_constant_folding_keeps_source_variable_writes(self):
        fn = self.compile_function("i = 1 - 1; acc = 0; r = acc;")
        optimized = optimize(fn)
        entry = optimized["blocks"][0]["instructions"]
        writes = [(i["dest"], i["args"]) for i in entry if i["op"] == "copy"]
        self.assertIn(("i", [0]), writes)
        self.assertIn(("acc", [0]), writes)

    def test_integer_division_folds_toward_zero(self):
        fn = self.compile_function("r = -3 / 2;")
        optimized = optimize(fn)
        copies = [i for b in optimized["blocks"] for i in b["instructions"]
                  if i["op"] == "copy" and i["dest"] == "r"]
        self.assertEqual(copies[-1]["args"], [-1])

    def test_allocator_colors_only_temporaries(self):
        fn = optimize(self.compile_function("i = 0; acc = i + 1; r = acc;"))
        allocation = allocate(fn)
        self.assertTrue(all(name.startswith("%t") for name in allocation["colors"]))

    def test_dce_keeps_potentially_trapping_division(self):
        fn = {"blocks": [{"label": "entry", "instructions": [
            {"op": "bin/", "dest": "%t1", "args": [1, 0]}],
            "terminator": {"op": "return", "values": []}}]}
        optimized = optimize(fn)
        self.assertEqual(optimized["blocks"][0]["instructions"][0]["op"], "bin/")


if __name__ == "__main__":
    unittest.main()
