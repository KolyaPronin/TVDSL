# Формат аннотированного AST (HW3, для HW4 и проекта)

Основа та же, что в HW2 (узлы, поля, `pos`). Проверка типов добавляет:

| Где | Поле | Значение |
|-----|------|----------|
| любой узел-выражение или условие | `ty` | `"int"`, `"int[]"`, `"bool"`, `"error"` |
| вызов функции с несколькими возвратами в `a, b = f(...)` | `ty` | `"(int, int[])"` (список типов результатов) |
| `VarDef`, `LocalVarDef`, `Var` слева от `=` | `ty` | тип переменной (для локальных без аннотации выведенный) |
| `Function`, `Formula` | `symbols` | таблица символов (список) |

Запись таблицы символов: `{"name", "kind", "ty", "declared_at": [строка, столбец], "declared_by", "annotated"}`.
`kind`: `param | return | local`; `declared_by`: `parameter | returns | uses | assignment`;
`annotated`: тип задан явно (`false` для выведенных). Неявно объявленные локальные (первым присваиванием) есть только в `symbols`,
в списке `uses` AST их нет.

## API

```python
from funny_types import check_source
from funny_parser import to_dict, pretty, desugar

r = check_source(text)          # r.module, r.errors, r.checked
r.errors                        # [Diagnostic(line, col, message, kind)]; kind: lexical | syntax | semantic
to_dict(r.module, with_types=True)   # JSON-совместимый словарь с ty и symbols
pretty(r.module, types=True)    # дерево с типами: BinOp op=+  : int
desugar(r.module)               # a[i] = v -> a = set(a, i, v); типы сохраняются (set имеет тип int[])
```

CLI: `python main.py check FILE --json` (AST с типами), `--symbols` (таблицы символов), `--desugar`, `--out`, `--errors`.

Пример (`f(x:int) returns r:int { r = x + 1; }`, фрагмент):

```json
{"node": "BinOp", "op": "+", "ty": "int",
 "left": {"node": "Var", "name": "x", "ty": "int"},
 "right": {"node": "Num", "value": 1, "ty": "int"}}
```

## Для HW4/проекта

Каждое выражение типизировано, поэтому IR/кодогенерация не вычисляют типы заново: `int` → JVM `int`, `int[]` → `ImmutableIntArray`,
кортеж `(int, int[])` → схема многозначного возврата. Все локальные (включая неявные) перечислены в `symbols` с типами.
