"""Семантическая проверка Funny: check_source(text) -> CheckResult."""
from funny_parser import parse_source

from .checker import Checker


class CheckResult:
    """module - AST (аннотированный, если checked); errors - Diagnostic(line, col, message, kind),
    kind: lexical | syntax | semantic; checked - дошла ли программа до семантической проверки."""

    def __init__(self, module, errors, tokens, checked):
        self.module, self.errors, self.tokens, self.checked = module, errors, tokens, checked


def check_source(text):
    """Лексер -> парсер (HW2) -> проверка имён и типов. Если есть лексические или
    синтаксические ошибки, они возвращаются сразу, семантика не проверяется."""
    r = parse_source(text, lenient_conditions=True)
    if r.errors:
        return CheckResult(r.module, r.errors, r.tokens, False)
    ck = Checker()
    try:
        ck.check_module(r.module)
    except RecursionError:
        ck.err((1, 1), "слишком глубокая вложенность выражений")
    errs = sorted(ck.errors, key=lambda d: (d.line, d.col))
    return CheckResult(r.module, errs, r.tokens, True)
