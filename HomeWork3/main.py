"""CLI проверки имён и типов Funny (HW3).
  python main.py check FILE [--json] [--pos] [--symbols] [--desugar] [--out F] [--errors F]
  python main.py check -e "код"
  python main.py test                  прогон тестов со статусами PASS/FAIL
  python main.py snapshot              пересоздать эталонные аннотированные AST (tests/snapshots)
Вывод: аннотированный AST (дерево с типами `: int` или --json) в stdout, ошибки в stderr
с позицией, строкой исходника и указателем. Код возврата: 0 - ошибок нет, 1 - есть.
"""
import argparse
import json
import os
import sys

from funny_parser import desugar, pretty, to_dict
from funny_types import check_source
from funny_types.dump import symbols_table


def read_source(a):
    if getattr(a, "expr", None) is not None:
        return a.expr, "<строка>"
    if a.file in (None, "-"):
        return sys.stdin.read(), "<stdin>"
    with open(a.file, encoding="utf-8") as f:
        return f.read(), a.file


def format_diag(d, text, name):
    lines = text.replace("\r", "").split("\n")
    src = lines[d.line - 1] if 0 < d.line <= len(lines) else ""
    pad = "".join("\t" if ch == "\t" else " " for ch in src[:d.col - 1])
    return f"{name}:{d.line}:{d.col}: ошибка [{d.kind}]: {d.message}\n    {src}\n    {pad}^"


def write_file(path, content):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def cmd_check(a):
    text, name = read_source(a)
    r = check_source(text)
    diags = [format_diag(d, text, name) for d in r.errors]
    for line in diags:
        print(line, file=sys.stderr)
    if a.errors:
        write_file(a.errors, "\n".join(diags) + "\n" if diags else "ошибок нет\n")
        print(f"Диагностика записана: {a.errors}", file=sys.stderr)
    module = desugar(r.module) if (a.desugar and r.checked and not r.errors) else r.module
    if a.symbols:
        out = symbols_table(module) if r.checked else "(таблицы символов нет: есть синтаксические ошибки)"
    elif a.json:
        out = json.dumps(to_dict(module, a.pos, r.checked), ensure_ascii=False, indent=2)
    else:
        out = pretty(module, types=r.checked)
    if a.out:
        write_file(a.out, out + "\n")
        print(f"Результат записан: {a.out}", file=sys.stderr)
    else:
        print(out)
    if r.errors:
        print(f"\nОшибок: {len(r.errors)}", file=sys.stderr)
    sys.exit(1 if r.errors else 0)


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
    from tests.cases import SNAPSHOTS, read, snapshot_path
    for name, rel in SNAPSHOTS.items():
        r = check_source(read(rel))
        assert not r.errors, (name, r.errors)
        write_file(snapshot_path(name), json.dumps(to_dict(r.module, with_types=True),
                                                    ensure_ascii=False, indent=1) + "\n")
        print("записан", snapshot_path(name))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Проверка имён и типов Funny (HW3)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check")
    p.add_argument("file", nargs="?")
    p.add_argument("-e", "--expr")
    p.add_argument("--json", action="store_true", help="аннотированный AST в JSON (поле ty у узлов)")
    p.add_argument("--pos", action="store_true", help="добавить pos в JSON")
    p.add_argument("--symbols", action="store_true", help="вывести таблицы символов вместо AST")
    p.add_argument("--desugar", action="store_true", help="обессахарить a[i] = v (типы сохраняются)")
    p.add_argument("--out", metavar="FILE", help="записать результат в файл")
    p.add_argument("--errors", metavar="FILE", help="записать диагностику в файл")
    p.set_defaults(f=cmd_check)
    sub.add_parser("test").set_defaults(f=cmd_test)
    sub.add_parser("snapshot").set_defaults(f=cmd_snapshot)
    a = ap.parse_args()
    a.f(a)
