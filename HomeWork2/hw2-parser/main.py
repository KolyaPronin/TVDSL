"""CLI парсера Funny (HW2).
  python main.py parse FILE [--json] [--pos] [--desugar] [--strict-predicates]
  python main.py parse -e "код"        разбор строки
  python main.py tokens FILE           токены с позициями (строка:столбец)
  python main.py test                  прогон тестов со статусами
  python main.py snapshot              пересоздать эталонные AST (tests/snapshots)
  python main.py lexer-table OUT.json  экспорт таблицы ДКА лексера (формат HW1)
Код возврата: 0 - ошибок нет, 1 - есть ошибки.
"""
import argparse
import json
import sys

from funny_parser import parse_source, to_dict, pretty, desugar


def read_source(a):
    if getattr(a, "expr", None) is not None:
        return a.expr, "<строка>"
    if a.file in (None, "-"):
        return sys.stdin.read(), "<stdin>"
    with open(a.file, encoding="utf-8") as f:
        return f.read(), a.file


def show_diag(d, text, name):
    lines = text.replace("\r", "").split("\n")
    src = lines[d.line - 1] if 0 < d.line <= len(lines) else ""
    pad = "".join("\t" if ch == "\t" else " " for ch in src[:d.col - 1])
    print(f"{name}:{d.line}:{d.col}: ошибка: {d.message}", file=sys.stderr)
    print(f"    {src}\n    {pad}^", file=sys.stderr)


def cmd_parse(a):
    text, name = read_source(a)
    r = parse_source(text, strict_predicates=a.strict_predicates)
    for d in r.errors:
        show_diag(d, text, name)
    module = desugar(r.module) if a.desugar else r.module
    if a.json:
        print(json.dumps(to_dict(module, a.pos), ensure_ascii=False, indent=2))
    else:
        print(pretty(module))
    if r.errors:
        print(f"\nОшибок: {len(r.errors)}", file=sys.stderr)
    sys.exit(1 if r.errors else 0)


def cmd_tokens(a):
    text, _ = read_source(a)
    from lexer import get_dfa
    from lexer.runner import tokenize
    for t in tokenize(get_dfa(), text):
        print(f"{t.line:4}:{t.col:<4} {t.name:12} {t.lexeme!r}")


def cmd_test(a):
    from tests.cases import run_all
    res = run_all()
    bad = 0
    for kind, name, exp, got, ok in res:
        bad += not ok
        if ok:
            print(f"[PASS] {kind:8} {name}")
        else:
            print(f"[FAIL] {kind:8} {name}\n         ожидалось: {exp}\n         получено:  {got}")
    print(f"\nИтого: {len(res) - bad}/{len(res)} пройдено")
    sys.exit(1 if bad else 0)


def cmd_snapshot(a):
    from tests.cases import EXAMPLES, example_source, snapshot_path
    for name in EXAMPLES:
        r = parse_source(example_source(name))
        assert not r.errors, (name, r.errors)
        with open(snapshot_path(name), "w", encoding="utf-8") as f:
            json.dump(to_dict(r.module), f, ensure_ascii=False, indent=1)
            f.write("\n")
        print("записан", snapshot_path(name))


def cmd_lexer_table(a):
    from lexer import get_dfa
    import os
    from lexer.export import save_json
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    save_json(get_dfa(), a.out)
    print("Таблица ДКА лексера записана:", a.out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Парсер Funny (HW2)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("parse")
    p.add_argument("file", nargs="?")
    p.add_argument("-e", "--expr")
    p.add_argument("--json", action="store_true")
    p.add_argument("--pos", action="store_true", help="добавить pos в JSON")
    p.add_argument("--desugar", action="store_true", help="обессахарить a[i] = v")
    p.add_argument("--strict-predicates", action="store_true",
                   help="запретить '->' в предикатах (как в EBNF спецификации; по умолчанию разрешена)")
    p.set_defaults(f=cmd_parse)
    t = sub.add_parser("tokens"); t.add_argument("file", nargs="?"); t.set_defaults(f=cmd_tokens)
    sub.add_parser("test").set_defaults(f=cmd_test)
    sub.add_parser("snapshot").set_defaults(f=cmd_snapshot)
    lt = sub.add_parser("lexer-table"); lt.add_argument("out"); lt.set_defaults(f=cmd_lexer_table)
    a = ap.parse_args()
    a.f(a)
