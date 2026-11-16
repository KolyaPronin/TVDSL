"""Минимизация ДКА алгоритмом Хопкрофта.

Начальное разбиение: по метке принятия (разные токены - разные классы,
непринимающие - один класс). Затем классы расщепляются, пока есть символ c и
класс A такие, что часть состояний класса Y ведёт по c в A, а часть - нет.
Сложность O(n * |Σ| * log n). Результат перенумеровывается обходом в ширину,
ловушка ставится последним состоянием.
"""
from collections import defaultdict, deque
from .dfa import DFA


def minimize(dfa: DFA) -> DFA:
    n, S = dfa.size(), len(dfa.trans[0])
    inv = [defaultdict(list) for _ in range(S)]
    for s in range(n):
        for c, t in enumerate(dfa.trans[s]):
            inv[c][t].append(s)

    groups = {}
    for s in range(n):
        groups.setdefault(dfa.accept.get(s), set()).add(s)
    P = [frozenset(g) for g in groups.values()]
    W = list(P)

    while W:
        A = W.pop()
        for c in range(S):
            X = set()
            for t in A:
                X.update(inv[c].get(t, ()))
            if not X:
                continue
            newP = []
            for Y in P:
                I = Y & X
                if I and len(I) < len(Y):
                    D = Y - X
                    newP += [I, D]
                    if Y in W:
                        W.remove(Y)
                        W += [I, D]
                    else:
                        W.append(I if len(I) <= len(D) else D)
                else:
                    newP.append(Y)
            P = newP

    cls = {s: i for i, blk in enumerate(P) for s in blk}
    k = len(P)
    rep = [next(iter(blk)) for blk in P]
    ctrans = [[cls[t] for t in dfa.trans[rep[i]]] for i in range(k)]
    cacc = {cls[s]: name for s, name in dfa.accept.items()}
    cstart = cls[dfa.start]
    ctrap = cls[dfa.trap]

    # BFS-нумерация, ловушка в конец
    order, seen, q = [], {cstart}, deque([cstart])
    while q:
        s = q.popleft()
        order.append(s)
        for t in ctrans[s]:
            if t not in seen:
                seen.add(t)
                q.append(t)
    order.remove(ctrap)
    order.append(ctrap)
    new = {old: i for i, old in enumerate(order)}
    trans = [[new[t] for t in ctrans[old]] for old in order]
    accept = {new[s]: name for s, name in cacc.items()}
    return DFA(trans, new[cstart], accept, new[ctrap], dfa.skip, dfa.names)
