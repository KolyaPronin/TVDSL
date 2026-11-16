# HW3. Семантические проверки и типы Funny

Python 3.8+, без внешних зависимостей. Использует лексер (HW1) и парсер/AST (HW2), копии которых лежат в `lexer/` и `funny_parser/`.

## Запуск (из папки проекта)

```bash
python main.py check examples/inference.fn                 # аннотированный AST с типами (: int)
python main.py check examples/inference.fn --symbols       # таблицы символов (вывод типов локальных)
python main.py check examples/types_ok.fn --json           # аннотированный AST в JSON (поле ty)
python main.py check examples/course/step07/good_array_update_sugar.funny --desugar
python main.py check examples/errors/types_multi.fn        # ошибки с позицией (stderr)
python main.py check examples/errors/types_multi.fn --errors build/errors.txt   # и в файл
python main.py check -e "f() returns r:int { r = y; }"
python main.py test                                        # 97 случаев со статусами PASS/FAIL
python -m unittest discover -s tests -t .                  # 23 unit-теста
bash demo.sh                                               # готовый сценарий демонстрации
```

Код возврата `check`: 0 - ошибок нет, 1 - есть. AST идёт в stdout, ошибки в stderr.

## Структура

| Файл | Назначение |
|------|-----------|
| `funny_types/types.py` | типы `int`, `int[]`, `bool`, переменные типа и унификация |
| `funny_types/symbols.py` | символы и сигнатуры |
| `funny_types/checker.py` | таблицы символов, проверка имён и типов, вывод типов локальных |
| `funny_types/dump.py` | вывод таблиц символов |
| `funny_parser/`, `lexer/` | парсер HW2 и лексер HW1 (изменения ниже) |
| `REPORT.md` | типы, правила, решения при расхождениях, ограничения |
| `AST.md` | формат аннотированного AST |
| `tests/cases.py`, `tests/test_types.py` | тесты, снапшоты в `tests/snapshots/` |
| `examples/` | программы: `course/` (из репозитория курса), `inference.fn`, `types_ok.fn`, `errors/` |

## Что изменено в копии парсера HW2

- `nodes.py`: у узлов поля `ty` и `sym` (аннотации), узел `ExprCond`, `to_dict(..., with_types)`, `pretty(..., types)`.
- `parser.py`: режим `lenient_conditions` (по умолчанию выключен, поведение HW2 прежнее): выражение на месте условия даёт `ExprCond`,
  ошибку типа выдаёт проверка («условие должно быть логическим, получен int»).
- `desugar.py`: сгенерированный вызов `set(...)` получает тип массива.

## Тесты

- **positive** (17): корректные программы, включая вывод типов, рекурсию, кортежи, формулы и кванторы.
- **negative** (33): неизвестные имена, повторные объявления, несовместимые типы, неверные аргументы, запись в параметры, видимость, вывод типов, несколько ошибок
  сразу; каждая с ожидаемыми строкой, столбцом и текстом.
- **course** (42): все программы из репозитория курса с ожидаемыми ошибками (16 семантических, 2 синтаксические, 1 расхождение курса).
- **snapshot** (5): регрессия на аннотированные AST; независимо от них эталон AST и таблицы символов собраны вручную в `test_types.py`.
- Случайные программы: 1500 заведомо корректных по типам (должны приниматься), 1500 произвольных и шумовой фазз (не падать, ошибки с позицией).

Подробности: `REPORT.md`.
