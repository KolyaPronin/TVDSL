"""Прогон строк через ДКА: maximal munch + позиции (строка/столбец с 1).

Отличие от HW1: токен хранит pos/line/col. Комментарий читается до конца строки
с ЛЮБЫМИ символами (в т.ч. не-ASCII): ДКА принимает ASCII-префикс, остаток
строки дочитывается здесь. Вне комментариев не-ASCII - по-прежнему ERROR,
кроме '→' (U+2192): это синоним '->' (токен ARROW), как в funny.md и примерах курса.
"""
from bisect import bisect_right
from collections import namedtuple

Token = namedtuple("Token", "name lexeme pos line col")


def line_starts(text):
    starts = [0]
    for i, ch in enumerate(text):
        if ch == "\n":
            starts.append(i + 1)
    return starts


def line_col(starts, pos):
    ln = bisect_right(starts, pos) - 1
    return ln + 1, pos - starts[ln] + 1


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

# Вычисляется начало токена, вычисляется  строка и столбец , создается токен и передается в парсер
def tokenize(dfa, text, keep_skip=False):
    """Самое длинное совпадение. Непокрытый символ -> Token('ERROR', ch, ...)."""
    starts = line_starts(text)
    out, pos, n = [], 0, len(text)
    while pos < n:
        ln, col = line_col(starts, pos)
        if text[pos] == "\u2192":      
            out.append(Token("ARROW", "\u2192", pos, ln, col))
            pos += 1
            continue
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
            out.append(Token("ERROR", text[pos], pos, ln, col))
            pos += 1
            continue
        end, name = last
        if name == "COMMENT":
            while end < n and text[end] not in "\r\n":
                end += 1
        if keep_skip or name not in dfa.skip:
            out.append(Token(name, text[pos:end], pos, ln, col))
        pos = end
    return out
