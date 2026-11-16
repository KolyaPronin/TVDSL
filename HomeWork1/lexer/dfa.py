"""НКА -> ДКА (subset construction) + ловушка.

Состояние ДКА = множество состояний НКА (замкнутое по eps).
Автомат ПОЛНЫЙ по алфавиту ASCII: пустое множество - это явная ловушка (trap):
из неё все переходы ведут в неё же, она не принимающая.
Принимающее состояние получает токен * минимальным приоритетом среди
принимающих НКА-состояний множества (так ключевые слова бьют IDENT).
"""


class DFA:
    def __init__(self, trans, start, accept, trap, skip, names):
        self.trans = trans    # trans[state][код символа 0..127] = state
        self.start = start
        self.accept = accept  # state -> имя токена
        self.trap = trap
        self.skip = set(skip)
        self.names = list(names)

    def size(self):
        return len(self.trans)


def eps_closure(nfa, states):
    stack, seen = list(states), set(states)
    while stack:
        s = stack.pop()
        for t in nfa.eps[s]:
            if t not in seen:
                seen.add(t)
                stack.append(t)
    return frozenset(seen)


def nfa_to_dfa(nfa, token_names, skip):
    start = eps_closure(nfa, {nfa.start})
    ids, order, trans = {start: 0}, [start], []
    i = 0
    while i < len(order):
        S = order[i]
        by_sym = [set() for _ in range(128)]
        for s in S:
            for chars, dst in nfa.edges[s]:
                for ch in chars:
                    by_sym[ord(ch)].add(dst)
        row = []
        for c in range(128):
            T = eps_closure(nfa, by_sym[c]) if by_sym[c] else frozenset()
            if T not in ids:
                ids[T] = len(order)
                order.append(T)
            row.append(ids[T])
        trans.append(row)
        i += 1
    accept = {}
    for S, sid in ids.items():
        prios = [nfa.accept[s] for s in S if s in nfa.accept]
        if prios:
            accept[sid] = token_names[min(prios)]
    return DFA(trans, 0, accept, ids[frozenset()], skip, token_names)
