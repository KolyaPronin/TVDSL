"""Дамп таблиц символов функций/формул (P06: "дамп таблиц типов")."""
from funny_parser.nodes import Function, Formula

_KIND = {"param": "параметр", "return": "возврат", "local": "локальная", "quant": "квантор"}
_HOW = {"parameter": "параметр", "returns": "returns", "uses": "uses", "assignment": "первое присваивание",
        "quantifier": "квантор"}


def symbols_table(module):
    out = []
    for it in module.items:
        if not isinstance(it, (Function, Formula)) or it.sym is None:
            continue
        head = f"{'функция' if isinstance(it, Function) else 'формула'} {it.name}"
        out.append(f"{head}  ({it.pos[0]}:{it.pos[1]})")
        out.append(f"  {'имя':<10}{'вид':<12}{'тип':<8}{'объявлена':<11}{'способ':<23}явный тип")
        for s in it.sym:
            pos = f"{s['declared_at'][0]}:{s['declared_at'][1]}"
            out.append(f"  {s['name']:<10}{_KIND[s['kind']]:<12}{s['ty']:<8}{pos:<11}"
                       f"{_HOW[s['declared_by']]:<23}{'да' if s['annotated'] else 'нет (выведен)'}")
        out.append("")
    return "\n".join(out).rstrip()
