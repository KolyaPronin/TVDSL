"""CLI.
  python main.py build [--out build]   построить ДКА, сохранить таблицу и REPORT.md
  python main.py test                  прогнать тесты, вывести статусы
  python main.py tokenize "текст"      токенизировать строку (или -f файл)
"""
import argparse
import os
import sys

from lexer import build
from lexer.export import save_json, save_csv
from lexer.runner import tokenize
from lexer.spec import TOKENS
from tests.cases import run_all


def make_report(stats, mini):
    rows = "\n".join(
        f"| {i} | `{n}` | `{r.replace('|', chr(92) + '|')}` | {'skip' if sk else 'accept'} |"
        for i, (n, r, sk) in enumerate(TOKENS))
    acc = {}
    for s, n in mini.accept.items():
        acc.setdefault(n, []).append(s)
    return f"""# Отчёт HW1: лексер Funny

## Регулярные выражения (порядок = приоритет)

| # | Токен | Регулярное выражение | Тип |
|---|-------|----------------------|-----|
{rows}

## Размеры автоматов

| Этап | Состояний |
|------|-----------|
| НКА (Томпсон, объединённый) | {stats['nfa_states']} |
| ДКА (subset construction), с ловушкой | {stats['dfa_states']} |
| Минимальный ДКА (Хопкрофт), с ловушкой | {stats['min_states']} |

Сжатие ДКА: {stats['dfa_states']} -> {stats['min_states']}.

## Ловушка

Автомат полный над ASCII (0..127). Ловушка - состояние **{mini.trap}** (последнее):
не принимающее, все 128 переходов ведут в неё же. В неё попадают недопустимые
продолжения (`!` без `=`, `/*`, `1a` как один токен и т.д.). Символы вне ASCII
в таблицу не входят: лексер (`lexer/runner.py`) сразу трактует `ord(c) >= 128`
как переход в ловушку и выдаёт токен ERROR.

## Формат таблицы

`build/dfa.json`: `start`, `trap`, `accepting` (состояние -> токен), `skip`,
`transitions[state][ascii_code] = next_state`. Дублируется в `build/dfa.csv`.

Старт: состояние {mini.start}. Принимающих состояний: {len(mini.accept)}.

## Тесты

Запуск: `python main.py test` или `python -m unittest discover -s tests -t .`.
Список входов и ожиданий: `tests/cases.py`.
"""


def cmd_build(a):
    mini, _, _, stats = build()
    os.makedirs(a.out, exist_ok=True)
    save_json(mini, os.path.join(a.out, "dfa.json"))
    save_csv(mini, os.path.join(a.out, "dfa.csv"))
    with open("REPORT.md", "w", encoding="utf-8") as f:
        f.write(make_report(stats, mini))
    print(f"НКА: {stats['nfa_states']} | ДКА: {stats['dfa_states']} | "
          f"минимальный ДКА: {stats['min_states']} | ловушка: {mini.trap}")
    print(f"Записано: {a.out}/dfa.json, {a.out}/dfa.csv, REPORT.md")


def cmd_test(a):
    mini, *_ = build()
    res = run_all(mini)
    bad = 0
    for kind, s, exp, got, ok in res:
        bad += not ok
        print(f"[{'PASS' if ok else 'FAIL'}] {kind:8} {s!r:40} ожидалось={exp} получено={got}"
              if not ok else f"[PASS] {kind:8} {s!r}")
    print(f"\nИтого: {len(res) - bad}/{len(res)} пройдено")
    sys.exit(1 if bad else 0)


def cmd_tokenize(a):
    mini, *_ = build()
    text = open(a.file, encoding="utf-8").read() if a.file else a.text
    for t in tokenize(mini, text):
        print(f"{t.pos:5} {t.name:12} {t.lexeme!r}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("--out", default="build"); b.set_defaults(f=cmd_build)
    t = sub.add_parser("test"); t.set_defaults(f=cmd_test)
    k = sub.add_parser("tokenize"); k.add_argument("text", nargs="?", default=""); k.add_argument("-f", "--file"); k.set_defaults(f=cmd_tokenize)
    a = ap.parse_args()
    a.f(a)
