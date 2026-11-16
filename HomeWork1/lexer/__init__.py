"""Конвейер: regex -> НКА -> ДКА -> минимальный ДКА."""
from .spec import TOKENS, TOKEN_NAMES, SKIP
from .nfa import build_nfa
from .dfa import nfa_to_dfa
from .minimize import minimize


def build():
    """Возвращает (минимальный ДКА, исходный ДКА, НКА, статистика)."""
    nfa = build_nfa(TOKENS)
    raw = nfa_to_dfa(nfa, TOKEN_NAMES, SKIP)
    mini = minimize(raw)
    stats = {
        "nfa_states": nfa.size(),
        "dfa_states": raw.size(),
        "min_states": mini.size(),
    }
    return mini, raw, nfa, stats
