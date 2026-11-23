"""Построение НКА по Томпсону.

Каждый узел AST -> фрагмент (start, end) с одним входом и одним выходом.
Рёбра: eps-переходы и переходы по множеству символов (компактнее, чем по одному).
Общий НКА: новое стартовое состояние с eps во все фрагменты токенов;
accept[state] = приоритет токена (индекс в списке, меньше = важнее).
"""
from .regex_parser import parse


class NFA:
    def __init__(self):
        self.eps = []      # eps[s] = set состояний
        self.edges = []    # edges[s] = [(frozenset символов, dst)]
        self.start = None
        self.accept = {}   # state -> индекс токена

    def new(self):
        self.eps.append(set())
        self.edges.append([])
        return len(self.eps) - 1

    def size(self):
        return len(self.eps)


def _build(nfa, node):
    kind = node[0]
    if kind == "eps":
        s, e = nfa.new(), nfa.new()
        nfa.eps[s].add(e)
    elif kind == "set":
        s, e = nfa.new(), nfa.new()
        nfa.edges[s].append((node[1], e))
    elif kind == "cat":
        s1, e1 = _build(nfa, node[1])
        s2, e2 = _build(nfa, node[2])
        nfa.eps[e1].add(s2)
        s, e = s1, e2
    elif kind == "alt":
        s1, e1 = _build(nfa, node[1])
        s2, e2 = _build(nfa, node[2])
        s, e = nfa.new(), nfa.new()
        nfa.eps[s] |= {s1, s2}
        nfa.eps[e1].add(e)
        nfa.eps[e2].add(e)
    elif kind in ("star", "plus", "opt"):
        s1, e1 = _build(nfa, node[1])
        s, e = nfa.new(), nfa.new()
        nfa.eps[s].add(s1)
        if kind != "plus":
            nfa.eps[s].add(e)       # можно пропустить (star, opt)
        if kind != "opt":
            nfa.eps[e1].add(s1)     # повтор (star, plus)
        nfa.eps[e1].add(e)
    else:
        raise ValueError(kind)
    return s, e


def build_nfa(tokens):
    nfa = NFA()
    nfa.start = nfa.new()
    for prio, (_name, regex, _skip) in enumerate(tokens):
        s, e = _build(nfa, parse(regex))
        nfa.eps[nfa.start].add(s)
        nfa.accept[e] = prio
    return nfa
