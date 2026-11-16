"""Парсер Funny: parse_source(text) -> ParseResult(module, errors, tokens)."""
from lexer import get_dfa
from lexer.runner import Token, tokenize, line_starts, line_col

from .nodes import to_dict, pretty
from .parser import Parser, Diagnostic
from .desugar import desugar


class ParseResult:
    def __init__(self, module, errors, tokens):
        self.module, self.errors, self.tokens = module, errors, tokens


def parse_source(text, strict_predicates=False, lenient_conditions=False):
    """Лексер (ДКА из HW1) -> парсер. Ошибки лексера и парсера в одном списке,
    отсортированы по позиции. Недопустимые символы пропускаются."""
    toks = tokenize(get_dfa(), text)
    lex_errors, good = [], []
    for t in toks:
        if t.name == "ERROR":
            lex_errors.append(Diagnostic(t.line, t.col, f"недопустимый символ {t.lexeme!r}", "lexical"))
        else:
            good.append(t)
    ln, col = line_col(line_starts(text), len(text))
    good.append(Token("EOF", "", len(text), ln, col))
    parser = Parser(good, strict_predicates, lenient_conditions)
    module = parser.parse_module()
    errors = sorted(lex_errors + parser.errors, key=lambda d: (d.line, d.col))
    return ParseResult(module, errors, good)
