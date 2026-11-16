"""Экспорт/импорт таблицы переходов (JSON и CSV) для лексера проекта (T0)."""
import json
from .dfa import DFA


def save_json(dfa: DFA, path: str):
    rows = ",\n".join("    " + json.dumps(r, separators=(",", ":")) for r in dfa.trans)
    head = {
        "alphabet": "ASCII 0..127, индекс столбца = код символа",
        "num_states": dfa.size(),
        "start": dfa.start,
        "trap": dfa.trap,
        "accepting": {str(s): n for s, n in sorted(dfa.accept.items())},
        "skip": sorted(dfa.skip),
        "token_priority": dfa.names,
    }
    body = json.dumps(head, ensure_ascii=False, indent=2)[:-2]  # без закрывающей "\n}"
    with open(path, "w", encoding="utf-8") as f:
        f.write(body + ',\n  "transitions": [\n' + rows + "\n  ]\n}\n")


def load_json(path: str) -> DFA:
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    return DFA(d["transitions"], d["start"],
               {int(k): v for k, v in d["accepting"].items()},
               d["trap"], d["skip"], d["token_priority"])


def save_csv(dfa: DFA, path: str):
    with open(path, "w", encoding="utf-8") as f:
        f.write("state,accept,start,trap," + ",".join(str(c) for c in range(128)) + "\n")
        for s, row in enumerate(dfa.trans):
            f.write(f"{s},{dfa.accept.get(s, '')},{int(s == dfa.start)},{int(s == dfa.trap)},"
                    + ",".join(map(str, row)) + "\n")
