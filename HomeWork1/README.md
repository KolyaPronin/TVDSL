# HW1. Лексер Funny: regex → НКА → ДКА → минимальный ДКА

Python 3.8+, без внешних зависимостей.

## Запуск

```bash
python main.py build                 # строит ДКА, пишет build/dfa.json, build/dfa.csv и REPORT.md
python main.py test                  # прогон тестовых строк со статусами PASS/FAIL
python -m unittest discover -s tests -t .   # то же через unittest
python main.py tokenize "while (x<=10) { x = x + 1; }"
python main.py tokenize -f program.fn
```

## Структура

| Файл | Назначение |
|------|-----------|
| `lexer/spec.py` | токены и регулярки, порядок = приоритет |
| `lexer/regex_parser.py` | regex → AST (рекурсивный спуск) |
| `lexer/nfa.py` | AST → НКА (Томпсон) |
| `lexer/dfa.py` | НКА → ДКА (subset construction), ловушка |
| `lexer/minimize.py` | минимизация Хопкрофта |
| `lexer/export.py` | JSON/CSV таблица, `load_json` для подключения в проект |
| `lexer/runner.py` | `accepts` (полное принятие) и `tokenize` (maximal munch) |
| `tests/cases.py` | тестовые строки и ожидания |
| `tests/test_lexer.py` | unittest-проверки автомата |

## Подключение к лексеру проекта (T0)

```python
from lexer.export import load_json
from lexer.runner import tokenize
dfa = load_json("build/dfa.json")
tokens = tokenize(dfa, source_text)   # Token(name, lexeme, pos); WS/COMMENT пропущены
```

Формат `dfa.json`: `start`, `trap`, `accepting` (состояние → токен), `skip`,
`transitions[state][код_ASCII] = следующее_состояние`.
Токен `ERROR` выдаётся на символ, не ведущий ни к какому токену (включая не-ASCII).
