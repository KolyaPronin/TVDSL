# Отчёт HW1: лексер Funny

## Регулярные выражения (порядок = приоритет)

| # | Токен | Регулярное выражение | Тип |
|---|-------|----------------------|-----|
| 0 | `KW_FUNCTION` | `function` | accept |
| 1 | `KW_RETURNS` | `returns` | accept |
| 2 | `KW_WHILE` | `while` | accept |
| 3 | `KW_IF` | `if` | accept |
| 4 | `KW_ELSE` | `else` | accept |
| 5 | `KW_ASSERT` | `assert` | accept |
| 6 | `KW_ASSUME` | `assume` | accept |
| 7 | `KW_INVARIANT` | `invariant` | accept |
| 8 | `KW_LENGTH` | `length` | accept |
| 9 | `IDENT` | `[a-zA-Z_][a-zA-Z0-9_]*` | accept |
| 10 | `INT` | `0\|[1-9][0-9]*` | accept |
| 11 | `WS` | `[ \t\r\n]+` | skip |
| 12 | `COMMENT` | `//[^\r\n]*` | skip |
| 13 | `EQ` | `==` | accept |
| 14 | `NEQ` | `!=` | accept |
| 15 | `LE` | `<=` | accept |
| 16 | `GE` | `>=` | accept |
| 17 | `LT` | `<` | accept |
| 18 | `GT` | `>` | accept |
| 19 | `ASSIGN` | `=` | accept |
| 20 | `PLUS` | `\+` | accept |
| 21 | `MINUS` | `-` | accept |
| 22 | `STAR` | `\*` | accept |
| 23 | `SLASH` | `/` | accept |
| 24 | `LPAREN` | `\(` | accept |
| 25 | `RPAREN` | `\)` | accept |
| 26 | `LBRACKET` | `\[` | accept |
| 27 | `RBRACKET` | `\]` | accept |
| 28 | `LBRACE` | `\{` | accept |
| 29 | `RBRACE` | `\}` | accept |
| 30 | `COMMA` | `,` | accept |
| 31 | `SEMI` | `;` | accept |

## Размеры автоматов

| Этап | Состояний |
|------|-----------|
| НКА (Томпсон, объединённый) | 181 |
| ДКА (subset construction), с ловушкой | 79 |
| Минимальный ДКА (Хопкрофт), с ловушкой | 76 |

Сжатие ДКА: 79 -> 76.

## Ловушка

Автомат полный над ASCII (0..127). Ловушка - состояние **75** (последнее):
не принимающее, все 128 переходов ведут в неё же. В неё попадают недопустимые
продолжения (`!` без `=`, `/*`, `1a` как один токен и т.д.). Символы вне ASCII
в таблицу не входят: лексер (`lexer/runner.py`) сразу трактует `ord(c) >= 128`
как переход в ловушку и выдаёт токен ERROR.

## Формат таблицы

`build/dfa.json`: `start`, `trap`, `accepting` (состояние -> токен), `skip`,
`transitions[state][ascii_code] = next_state`. Дублируется в `build/dfa.csv`.

Старт: состояние 0. Принимающих состояний: 73.

## Тесты

Запуск: `python main.py test` или `python -m unittest discover -s tests -t .`.
Список входов и ожиданий: `tests/cases.py`.
