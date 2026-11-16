"""Прогон строк через ДКА: полное принятие и токенизация (maximal munch)."""
from collections import namedtuple

Token = namedtuple("Token", "name lexeme pos")


def accepts(dfa, s):
    """Имя токена, если ВСЯ строка s - один токен, иначе None."""
    state = dfa.start
    for ch in s:
        o = ord(ch)
        if o >= 128:
            return None
        state = dfa.trans[state][o]
        if state == dfa.trap:
            return None
    return dfa.accept.get(state)


def tokenize(dfa, text, keep_skip=False):
    """Самое длинное совпадение. Непокрытый символ -> Token('ERROR', ch, pos)."""
    out, pos, n = [], 0, len(text)
    while pos < n:
        state, last, i = dfa.start, None, pos
        while i < n:
            o = ord(text[i])
            if o >= 128:
                break
            state = dfa.trans[state][o]
            if state == dfa.trap:
                break
            i += 1
            if state in dfa.accept:
                last = (i, dfa.accept[state])
        if last is None:
            out.append(Token("ERROR", text[pos], pos))
            pos += 1
            continue
        end, name = last
        if keep_skip or name not in dfa.skip:
            out.append(Token(name, text[pos:end], pos))
        pos = end
    return out
