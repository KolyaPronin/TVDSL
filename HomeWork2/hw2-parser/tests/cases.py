"""Данные тестов HW2 + общий прогон (используется main.py test и unittest)."""
import json
import os

from funny_parser import parse_source, to_dict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = "f() returns r: int "   # заголовок: следующий токен в столбце 20

# --- позитивные: разбор без ошибок ---
POSITIVE = [
    ("минимальная функция", H + "{ }"),
    ("присваивание", H + "{ r = 1; }"),
    ("if/else", H + "{ if (r > 1) r = 1; else r = 2; }"),
    ("while + invariant", H + "{ while (r < 10) invariant r >= 0 { r = r + 1; } }"),
    ("assert/assume", H + "{ assert r == r; assume true; }"),
    ("массив: чтение и запись", "f(a: int[]) returns b: int[] { b = a; b[0] = a[1]; }"),
    ("кортеж", "g() returns x: int, y: int { x = 1; y = 2; } f() returns p: int, q: int { p, q = g(); }"),
    ("requires/ensures/uses", "f(x: int) requires x > 0 returns r: int ensures r == x uses t: int, u { t = x; }"),
    ("формула и ссылка", "p(x: int) => x > 0  f(x: int) requires p(x) returns r: int { }"),
    ("кванторы", "f(a: int[]) requires forall(i: int | exists(j: int | a[j] == i) or i < 0) returns r: int { }"),
    ("префикс function", "function f() returns r: int { }"),
    ("русский комментарий", "// привет, мир\nf() returns r: int { } // конец"),
    ("CRLF", "f()\r\nreturns r: int\r\n{\r\n  r = 1;\r\n}\r\n"),
    ("вложенные блоки", H + "{ { { r = 1; } } }"),
    ("length и унарный минус", "f(a: int[]) returns r: int { r = -length(a) * -1; }"),
    ("P03: валидный пример", "function f(x:int) returns r:int { r = x + 1; }"),
    ("P06: валидный пример", "function inc(x:int) returns r:int { r = x + 1; }"),
    ("P06: запись в параметр (ошибка семантики, не синтаксиса)", "function bad(a:int[]) returns r:int { a = a; }"),
    ("'->' в предикате", "f() requires a > 1 -> b > 1 returns r: int { }"),
    ("'→' (Юникод) как импликация", "p(a: int[]) => forall (k:int | k > 0 \u2192 a[k] > 0);"),
    ("формулы с ';' и без", "p() => true;  q() => false  r() => true;"),
]

# --- негативные: (имя, исходник, [(строка, столбец, подстрока сообщения)]) ---
NEGATIVE = [
    ("пустой ввод", "", [(1, 1, "пуст")]),
    ("только пробелы", "  \n ", [(2, 2, "пуст")]),
    ("незакрытая круглая скобка", H + "{ r = (1 + 2; }", [(1, 32, "')'")]),
    ("незакрытый блок", H + "{ r = 1;", [(1, 28, "'}'")]),
    ("лишний токен после функции", H + "{ r = 1; } }", [(1, 31, "имя функции")]),
    ("неверный оператор в условии", H + "{ if (r = 1) r = 2; }", [(1, 28, "оператор сравнения")]),
    ("неверный оператор в выражении", H + "{ r = 1 +* 2; }", [(1, 29, "выражение")]),
    ("нет точки с запятой", H + "{ r = 1 r = 2; }", [(1, 28, "';'")]),
    ("нет returns", "f() { r = 1; }", [(1, 5, "'returns'")]),
    ("нет типа параметра", "f(a) returns r: int { }", [(1, 4, "':'")]),
    ("недопустимый символ", H + "{ r = 1 # 2; }", [(1, 28, "недопустимый символ"), (1, 30, "';'")]),
    ("кортеж без вызова", H + "{ a, b = 1; }", [(1, 29, "вызова функции")]),
    ("квантор в условии", H + "{ if (forall(i: int | i > 0)) r = 1; }", [(1, 26, "кванторы")]),
    ("else без if", H + "{ else r = 1; }", [(1, 22, "оператор")]),
    ("вызов как оператор", H + "{ g(1); }", [(1, 23, "не поддерживается")]),
    ("незакрытая квадратная", H + "{ r = a[1; }", [(1, 29, "']'")]),
    ("лишняя ')'", H + "{ r = 1); }", [(1, 27, "';'")]),
    ("нет тела", "f() returns r: int", [(1, 19, "оператор")]),
    ("while без '('", H + "{ while r < 1) r = 2; }", [(1, 28, "'('")]),
    ("не-ASCII вне комментария", H + "{ } я", [(1, 24, "недопустимый символ")]),
    ("несколько ошибок с восстановлением",
     "f() returns r: int {\n  r = ;\n  r = 1;\n  r = (2;\n}\ng() returns s: int { s = 0; }",
     [(2, 7, "выражение"), (4, 9, "')'")]),
    ("P03: невалидный пример (параметр без типа)",
     "function f(x) returns r { if (x) r = 1 else r = 2 }", [(1, 13, "':'")]),
    ("P04: невалидный пример (нет ')')",
     "function f(x returns r { r = x + ; }", [(1, 14, "':'")]),
]

# --- примеры курса: project/examples/stepNN/*.funny ---
# Синтаксические ошибки ожидаются ТОЛЬКО в этих 4 файлах. Остальные bad_* - ошибки
# семантики (неизвестное имя, арность, запись в параметр...): парсер обязан их принять,
# их ловит HW3.
COURSE_SYNTAX_ERRORS = {
    "step01/bad_missing_semicolon": [(3, 1, "';'")],
    "step04/bad_int_condition": [(3, 10, "оператор сравнения")],
    "step04/bad_missing_paren": [(2, 15, "')'")],
    "step11/bad_assert_nonpredicate": [(3, 13, "оператор сравнения")],
}

EXAMPLES = ["sum", "max", "formulas", "array_update", "tuple"]


def course_files():
    import glob
    base = os.path.join(ROOT, "examples", "course")
    return sorted(os.path.relpath(f, base)[:-len(".funny")].replace(os.sep, "/")
                  for f in glob.glob(os.path.join(base, "*", "*.funny")))


def course_source(key):
    with open(os.path.join(ROOT, "examples", "course", key + ".funny"), encoding="utf-8") as f:
        return f.read()


def snapshot_path(name):
    return os.path.join(ROOT, "tests", "snapshots", name + ".json")


def example_source(name):
    with open(os.path.join(ROOT, "examples", name + ".fn"), encoding="utf-8") as f:
        return f.read()


def run_all():
    """-> [(вид, имя, ожидалось, получено, ok)]"""
    res = []
    for name, src in POSITIVE:
        errs = [repr(e) for e in parse_source(src).errors]
        res.append(("positive", name, [], errs, not errs))
    for name, src, exp in NEGATIVE:
        got = [(e.line, e.col, e.message) for e in parse_source(src).errors]
        ok = len(got) == len(exp) and all(
            g[0] == e[0] and g[1] == e[1] and e[2] in g[2] for g, e in zip(got, exp))
        res.append(("negative", name, exp, got, ok))
    for key in course_files():
        exp = COURSE_SYNTAX_ERRORS.get(key, [])
        got = [(e.line, e.col, e.message) for e in parse_source(course_source(key)).errors]
        ok = len(got) == len(exp) and all(
            g[0] == e[0] and g[1] == e[1] and e[2] in g[2] for g, e in zip(got, exp))
        res.append(("course", key, exp, got, ok))
    for name in EXAMPLES:
        r = parse_source(example_source(name))
        with open(snapshot_path(name), encoding="utf-8") as f:
            snap = json.load(f)
        ok = not r.errors and to_dict(r.module) == snap
        res.append(("snapshot", name, "tests/snapshots/%s.json" % name,
                    [repr(e) for e in r.errors] or "AST отличается", ok))
    return res
