"""Данные тестов HW3 + общий прогон (main.py test и unittest).
Негативные ожидания: [(строка, столбец, подстрока сообщения)]; число ошибок должно совпасть."""
import json
import os

from funny_types import check_source
from funny_parser import to_dict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# --- позитивные: ошибок нет ---
POSITIVE = [
    ("арифметика и унарный минус", "f(x:int) returns r:int { r = -x * (x + 1) / 2 - 3; }"),
    ("копирование и обновление массива", "f(a:int[]) returns b:int[] { b = a; b[0] = a[1] + 1; }"),
    ("рекурсия и вызов функции из конца файла",
     "main() returns r:int { r = later(2); }\n"
     "later(x:int) returns y:int { if (x == 0) y = 0; else y = later(x - 1); }"),
    ("кортежный возврат", "g() returns a:int, b:int { a = 1; b = 2; }\n"
                          "f() returns r:int { x, y = g(); r = x + y; }"),
    ("вывод: uses без типа, тип по присваиванию",
     "f() returns r:int uses t { t = 1; t = t + 2; r = t; }"),
    ("вывод: массив по присваиванию и обновлению",
     "f(a:int[]) returns r:int uses t { t = a; t[0] = 1; r = t[0]; }"),
    ("вывод из контекста (арифметика)", "f() returns r:int uses t { r = t + 1; t = 2; }"),
    ("вывод по цепочке", "f() returns r:int uses x, y { x = y; y = 1; r = x; }"),
    ("локальная без uses, введена в ветке if",
     "f(x:int) returns r:int { if (x > 0) t = 1; else t = 2; r = t; }"),
    ("формулы и кванторы",
     "sorted(a:int[], n:int) => forall(i:int | not (i >= 0 and i < n - 1) or a[i] <= a[i + 1]);\n"
     "f(a:int[]) requires length(a) > 0 and sorted(a, length(a)) returns r:int ensures r == a[0] { r = a[0]; }"),
    ("формула вызывает формулу", "p(x:int) => x > 0;  q(x:int) => p(x) and x < 10;"),
    ("сравнение массивов ==", "f(a:int[]) returns b:int[] ensures b == a { b = a; }"),
    ("функция в предикате", "g(x:int) returns y:int { y = x; }\n"
                            "f(x:int) requires g(x) > 0 returns r:int { r = x; }"),
    ("вложенные кванторы с разными именами",
     "f(a:int[]) requires forall(i:int | exists(j:int | a[j] == i) or i < 0) returns r:int { r = 0; }"),
    ("локальная с явным типом", "f() returns r:int uses t:int[] { r = 0; }"),
    ("length в условии и индексе", "f(a:int[]) returns r:int { if (length(a) > 1) r = a[length(a) - 1]; else r = 0; }"),
    ("инвариант и assert", "f(n:int) returns r:int { i = 0; r = 0; while (i < n) invariant i >= 0 "
                           "{ i = i + 1; } assert i >= 0; assume true; }"),
]

# --- негативные ---
NEGATIVE = [
    ("неизвестный идентификатор", "f() returns r:int {\n    r = y;\n}", [(2, 9, "неизвестный идентификатор")]),
    ("использование до первого присваивания", "f() returns r:int {\n    r = i;\n    i = 1;\n}",
     [(2, 9, "до первого присваивания")]),
    ("повторный параметр", "f(x:int, x:int) returns r:int { r = x; }", [(1, 10, "повторное объявление")]),
    ("параметр и возврат с одним именем", "f(x:int) returns x:int { }", [(1, 18, "повторное объявление")]),
    ("повтор в uses", "f() returns r:int uses t, t { t = 1; r = t; }", [(1, 27, "повторное объявление")]),
    ("повторное определение функции", "f() returns r:int { r = 1; }\nf() returns r:int { r = 2; }",
     [(2, 1, "повторное определение")]),
    ("имя функции совпадает с формулой", "p(x:int) => x > 0;\np() returns r:int { r = 1; }",
     [(2, 1, "повторное определение")]),
    ("int[] присваивается int", "f(a:int[]) returns r:int {\n    r = a;\n}", [(2, 9, "несовместимые типы")]),
    ("арифметика над массивом", "f(a:int[]) returns r:int {\n    r = a + 1;\n}", [(2, 9, "ожидался int, получен int[]")]),
    ("int присваивается int[]", "f(x:int) returns b:int[] {\n    b = x;\n}", [(2, 9, "несовместимые типы")]),
    ("неверный тип аргумента", "g(a:int[]) returns r:int { r = 1; }\nf(x:int) returns r:int {\n    r = g(x);\n}",
     [(3, 11, "аргумент 1")]),
    ("формула вызвана как функция", "p(x:int) => x > 0;\nf(x:int) returns r:int {\n    r = p(x);\n}",
     [(3, 9, "формула")]),
    ("функция использована как формула",
     "g(x:int) returns r:int { r = x; }\nf(x:int) returns r:int ensures g(x) { r = x; }",
     [(2, 32, "функция, а не формула")]),
    ("неизвестная формула", "f(x:int) requires nope(x) returns r:int { r = x; }", [(1, 19, "неизвестная формула")]),
    ("слишком много переменных в кортеже",
     "g(x:int[]) returns a:int, b:int[] { a = 1; b = x; }\nf(x:int[]) returns r:int {\n    p, q, s = g(x);\n    r = 0;\n}",
     [(3, 15, "возвращает значений: 2")]),
    ("тип элемента кортежа",
     "g(x:int[]) returns a:int, b:int[] { a = 1; b = x; }\nf(x:int[]) returns r:int {\n    p, q = g(x);\n    r = q;\n}",
     [(4, 9, "несовместимые типы")]),
    ("повтор переменной в кортеже",
     "g() returns a:int, b:int { a = 1; b = 2; }\nf() returns r:int {\n    x, x = g();\n    r = x;\n}",
     [(3, 8, "дважды")]),
    ("индексирование не массива", "f(x:int) returns r:int {\n    r = x[0];\n}", [(2, 9, "ожидался int[]")]),
    ("условие while не логическое", "f(n:int) returns r:int {\n    r = 0;\n    while (n) { r = 1; }\n}",
     [(3, 12, "логическое выражение")]),
    ("сравнение int и int[]", "f(a:int[], x:int) returns r:int {\n    r = 0;\n    if (a == x) r = 1;\n}",
     [(3, 9, "нельзя сравнивать")]),
    ("< на массивах", "f(a:int[]) returns r:int {\n    r = 0;\n    if (a < 1) r = 1;\n}",
     [(3, 9, "ожидался int, получен int[]")]),
    ("квантор перекрывает параметр", "f(k:int) requires forall(k:int | k > 0) returns r:int { r = 1; }",
     [(1, 26, "квантора")]),
    ("requires использует возвращаемое", "f(x:int) requires r > 0 returns r:int { r = x; }", [(1, 19, "недоступна")]),
    ("ensures использует локальную", "f(x:int) returns r:int ensures t > 0 uses t { t = 1; r = x; }", [(1, 32, "недоступна")]),
    ("конфликт выведенного типа", "f(a:int[]) returns r:int {\n    t = 1;\n    t = a;\n    r = 0;\n}",
     [(3, 9, "выведен в 2:5")]),
    ("тип не выводится", "f() returns r:int uses t { r = 1; }", [(1, 24, "не удалось вывести")]),
    ("явный тип локальной нарушен", "f() returns r:int uses t:int[] { t = 1; r = 0; }", [(1, 38, "несовместимые типы")]),
    ("индексирование локальной int", "f() returns r:int uses t: int { t[0] = 1; r = 0; }", [(1, 33, "ожидался int[]")]),
    ("три ошибки в одной программе",
     "f(a:int[]) returns r:int {\n    r = x;\n    r = a;\n    a = 1;\n}",
     [(2, 9, "неизвестный идентификатор"), (3, 9, "несовместимые типы"), (4, 5, "только для чтения")]),
    ("вложенное обновление", "f() returns b:int[] {\n    b[0][1] = 1;\n}", [(2, 5, "не поддерживается")]),
    ("обновление неизвестного массива", "f() returns r:int {\n    q[0] = 1;\n    r = 0;\n}",
     [(2, 5, "неизвестный идентификатор")]),
    ("length с двумя аргументами", "f(a:int[]) returns r:int { r = length(a, a); }", [(1, 32, "length")]),
    ("синтаксическая ошибка: семантика не проверяется", "f() returns r:int { r = ; x = y; }",
     [(1, 25, "выражение")]),
]

# --- программы курса (examples/course) ---
COURSE_SYNTAX_BAD = {
    "step01/bad_missing_semicolon": [(3, 1, "';'")],
    "step04/bad_missing_paren": [(2, 15, "')'")],
}
COURSE_SEMANTIC_BAD = {
    "step01/bad_unknown_identifier": [(2, 9, "неизвестный идентификатор")],
    "step02/bad_arg_count": [(4, 9, "ожидает аргументов")],
    "step02/bad_unknown_function": [(2, 9, "неизвестная функция")],
    "step03/bad_multi_in_expr": [(4, 9, "многозначный")],
    "step03/bad_tuple_mismatch": [(4, 9, "возвращает значений")],
    "step04/bad_int_condition": [(3, 9, "логическое выражение")],
    "step05/bad_modify_param": [(2, 5, "только для чтения")],
    "step06/bad_modify_param_array": [(2, 5, "только для чтения")],
    "step07/bad_index_not_int": [(3, 7, "индекс массива")],
    "step08/bad_length_on_int": [(2, 16, "length")],
    "step09/bad_ensures_unknown": [(1, 34, "неизвестный идентификатор")],
    "step10/bad_invariant_undeclared": [(5, 19, "неизвестный идентификатор")],
    "step11/bad_assert_nonpredicate": [(3, 12, "логическое выражение")],
    "step12/bad_formula_arity": [(5, 12, "ожидает аргументов")],
    "step13/bad_arg_mismatch_recursion": [(2, 9, "ожидает аргументов")],
    "step14/bad_minmax_tuple_use": [(5, 9, "возвращает значений")],
}
# Файл назван good_, но пишет в параметр n (n = n - 1). funny.ru.md и project_spec запрещают запись
# в параметры (и сам курс считает bad_modify_param ошибкой), поэтому здесь ожидается ошибка.
COURSE_INCONSISTENT = {
    "step05/good_while_nested": [(5, 9, "только для чтения")],
}

# --- типизированные снапшоты (регрессия) ---
SNAPSHOTS = {
    "inference": "examples/inference.fn",
    "types_ok": "examples/types_ok.fn",
    "multi_return": "examples/course/step03/good_multi_return.funny",
    "array_sugar": "examples/course/step07/good_array_update_sugar.funny",
    "formulas": "examples/course/step12/good_formulas_sorted.funny",
}


def snapshot_path(name):
    return os.path.join(ROOT, "tests", "snapshots", name + ".json")


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def course_files():
    base = os.path.join(ROOT, "examples", "course")
    out = []
    for step in sorted(os.listdir(base)):
        for fn in sorted(os.listdir(os.path.join(base, step))):
            if fn.endswith(".funny"):
                out.append(f"{step}/{fn[:-6]}")
    return out


def matches(errs, exp):
    got = [(e.line, e.col, e.message) for e in errs]
    ok = len(got) == len(exp) and all(g[0] == x[0] and g[1] == x[1] and x[2] in g[2]
                                      for g, x in zip(got, exp))
    return ok, got


def run_all():
    """-> [(вид, имя, ожидалось, получено, ok)]"""
    res = []
    for name, src in POSITIVE:
        errs = [repr(e) for e in check_source(src).errors]
        res.append(("positive", name, [], errs, not errs))
    for name, src, exp in NEGATIVE:
        ok, got = matches(check_source(src).errors, exp)
        res.append(("negative", name, exp, got, ok))
    for name in course_files():
        errs = check_source(read(f"examples/course/{name}.funny")).errors
        step, base = name.split("/")
        if name in COURSE_SYNTAX_BAD:
            exp = COURSE_SYNTAX_BAD[name]
        elif name in COURSE_SEMANTIC_BAD:
            exp = COURSE_SEMANTIC_BAD[name]
        elif name in COURSE_INCONSISTENT:
            exp = COURSE_INCONSISTENT[name]
        elif base.startswith("good_"):
            exp = []
        else:
            res.append(("course", name, "файл не классифицирован", [], False))
            continue
        ok, got = matches(errs, exp)
        res.append(("course", name, exp, got, ok))
    for name, rel in SNAPSHOTS.items():
        r = check_source(read(rel))
        with open(snapshot_path(name), encoding="utf-8") as f:
            snap = json.load(f)
        ok = not r.errors and to_dict(r.module, with_types=True) == snap
        res.append(("snapshot", name, snapshot_path(name), [repr(e) for e in r.errors] or "AST отличается", ok))
    return res
