# Формат AST

API (Python):

```python
from funny_parser import parse_source, to_dict, pretty, desugar
r = parse_source(text)            # r.module, r.errors, r.tokens
r.errors                          # [Diagnostic(line, col, message, kind)], kind: syntax | lexical
pretty(r.module)                  # дерево для чтения
to_dict(r.module, with_pos=False) # словарь для JSON
desugar(r.module)                 # копия без ArrayAssign
```

Каждый узел: поля из `_fields` и `pos = (строка, столбец)`. Сравнение `==` игнорирует `pos`.
В JSON ключ `"node"` - имя класса, `"pos": [строка, столбец]` добавляется флагом `--pos`.

| Узел | Поля |
|------|------|
| Module | items (Function / Formula / ErrorNode) |
| Function | name, params, requires, returns, ensures, uses, body |
| Formula | name, params, body |
| VarDef | name, type (`int` / `int[]`) |
| LocalVarDef | name, type (`int` / `int[]` / null) |
| Assign | targets (список Var; больше одного - кортеж), value |
| ArrayAssign | target (Index), value - сахар `a[i] = v` |
| If | cond, then_branch, else_branch (null) |
| While | cond, invariant (null = true), body |
| Block | statements |
| Assert, Assume | pred |
| Num | value (int) |
| Var | name |
| Index | base, index |
| Call | name, args (включая `length`) |
| Unary | op (`-`), operand |
| BinOp | op (`+ - * /`), left, right |
| BoolLit | value |
| Compare | op (`== != < > <= >=`), left, right |
| Not | operand |
| Logic | op (`and` / `or` / `->`), left, right |
| Quantifier | kind (`forall` / `exists`), var (VarDef), body |
| FormulaRef | name, args |
| ErrorNode | message (место, где разбор восстановился после ошибки) |

`requires`, `ensures`, `invariant`, `else_branch` равны `null`, если не заданы.
