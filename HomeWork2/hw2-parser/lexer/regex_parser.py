"""Разбор regex в AST рекурсивным спуском.

Грамматика (приоритет: * + ? > конкатенация > |):
  alt     := cat ('|' cat)*
  cat     := postfix*
  postfix := atom ('*' | '+' | '?')*
  atom    := '(' alt ')' | '[' class ']' | '.' | '\\' esc | literal

Узлы AST (кортежи):
  ('eps',)  ('set', frozenset_символов)  ('cat',a,b)  ('alt',a,b)
  ('star',a)  ('plus',a)  ('opt',a)
Любой одиночный символ - это 'set' из одного элемента, класс - 'set' из многих.
"""
from .spec import ALPHABET

ALL = frozenset(ALPHABET)
ESC = {"n": "\n", "r": "\r", "t": "\t"}


class RegexError(Exception):
    pass


class _Parser:
    def __init__(self, s):
        self.s, self.i = s, 0

    def peek(self):
        return self.s[self.i] if self.i < len(self.s) else None

    def eat(self):
        c = self.s[self.i]
        self.i += 1
        return c

    def fail(self, msg):
        raise RegexError(f"{msg} (позиция {self.i} в {self.s!r})")

    def parse(self):
        node = self.alt()
        if self.peek() is not None:
            self.fail(f"неожиданный символ {self.peek()!r}")
        return node

    def alt(self):
        node = self.cat()
        while self.peek() == "|":
            self.eat()
            node = ("alt", node, self.cat())
        return node

    def cat(self):
        node = None
        while self.peek() is not None and self.peek() not in "|)":
            f = self.postfix()
            node = f if node is None else ("cat", node, f)
        return node if node is not None else ("eps",)

    def postfix(self):
        node = self.atom()
        while self.peek() in ("*", "+", "?"):
            node = ({"*": "star", "+": "plus", "?": "opt"}[self.eat()], node)
        return node

    def atom(self):
        c = self.peek()
        if c is None:
            self.fail("ожидался атом")
        if c == "(":
            self.eat()
            node = self.alt()
            if self.peek() != ")":
                self.fail("нет закрывающей ')'")
            self.eat()
            return node
        if c == "[":
            return self.char_class()
        if c == ".":
            self.eat()
            return ("set", ALL)
        if c == "\\":
            self.eat()
            return ("set", frozenset(self.escaped()))
        if c in "*+?":
            self.fail(f"оператор {c!r} без операнда")
        return ("set", frozenset(self.ascii(self.eat())))

    def ascii(self, c):
        if ord(c) >= 128:
            self.fail(f"символ {c!r} вне ASCII")
        return c

    def escaped(self):
        if self.peek() is None:
            self.fail("обрыв после '\\'")
        c = self.eat()
        return self.ascii(ESC.get(c, c))

    def class_char(self):
        c = self.peek()
        if c is None:
            self.fail("нет закрывающей ']'")
        self.eat()
        return self.escaped() if c == "\\" else self.ascii(c)

    def char_class(self):
        self.eat()  # [
        negate = self.peek() == "^"
        if negate:
            self.eat()
        chars = set()
        while self.peek() != "]":
            lo = self.class_char()
            if self.peek() == "-" and self.i + 1 < len(self.s) and self.s[self.i + 1] != "]":
                self.eat()
                hi = self.class_char()
                if ord(lo) > ord(hi):
                    self.fail(f"плохой диапазон {lo!r}-{hi!r}")
                chars.update(chr(k) for k in range(ord(lo), ord(hi) + 1))
            else:
                chars.add(lo)
        self.eat()  # ]
        if not chars and not negate:
            self.fail("пустой класс")
        return ("set", frozenset(ALL - chars if negate else chars))


def parse(regex: str):
    return _Parser(regex).parse()
