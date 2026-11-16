"""Конвейер HW1: regex -> НКА -> ДКА -> минимальный ДКА (+ кэш для парсера)."""
from .spec import TOKENS, TOKEN_NAMES, SKIP
from .nfa import build_nfa
from .dfa import nfa_to_dfa
from .minimize import minimize

_cache = None


def build():
    """Возвращает (минимальный ДКА, исходный ДКА, НКА, статистика)."""
    nfa = build_nfa(TOKENS)
    raw = nfa_to_dfa(nfa, TOKEN_NAMES, SKIP)
    mini = minimize(raw)
    stats = {"nfa_states": nfa.size(), "dfa_states": raw.size(), "min_states": mini.size()}
    return mini, raw, nfa, stats


def get_dfa():
    """Минимальный ДКА лексера, строится один раз."""
    global _cache
    if _cache is None:
        _cache = build()[0]
    return _cache
