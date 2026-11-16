"""Тестовые данные: (вход, ожидаемый результат) + общий прогон."""
from lexer.runner import accepts, tokenize

# --- A. Полное принятие: вся строка = один токен (имя) или None ---
ACCEPT_CASES = [
    ("", None),                      # пустая строка
    (" ", "WS"), ("\t", "WS"), ("\r\n", "WS"), (" \t\r\n \n", "WS"),
    ("0", "INT"), ("7", "INT"), ("10", "INT"), ("123456", "INT"),
    ("00", None), ("01", None), ("007", None),   # отрицательные: ведущие нули
    ("-1", None),                    # унарного минуса в токене нет
    ("x", "IDENT"), ("_", "IDENT"), ("_a1", "IDENT"), ("a_b_2", "IDENT"),
    ("Foo", "IDENT"), ("1a", None),
    ("function", "KW_FUNCTION"), ("returns", "KW_RETURNS"), ("while", "KW_WHILE"),
    ("if", "KW_IF"), ("else", "KW_ELSE"), ("assert", "KW_ASSERT"),
    ("assume", "KW_ASSUME"), ("invariant", "KW_INVARIANT"), ("length", "KW_LENGTH"),
    ("functions", "IDENT"), ("iff", "IDENT"), ("Function", "IDENT"), ("length_", "IDENT"),
    ("(", "LPAREN"), (")", "RPAREN"), ("[", "LBRACKET"), ("]", "RBRACKET"),
    ("{", "LBRACE"), ("}", "RBRACE"), (",", "COMMA"), (";", "SEMI"),
    ("+", "PLUS"), ("-", "MINUS"), ("*", "STAR"), ("/", "SLASH"),
    ("==", "EQ"), ("!=", "NEQ"), ("<=", "LE"), (">=", "GE"),
    ("<", "LT"), (">", "GT"), ("=", "ASSIGN"),
    ("!", None), ("===", None), ("=>", None), ("<>", None),
    ("//", "COMMENT"), ("//abc", "COMMENT"), ("// a b c", "COMMENT"),
    ("//x\n", None), ("//x\r", None),  # конец строки в комментарий не входит
    ("/*", None),
    ("я", None), ("é", None), ("€", None), ("a\u00e9", None),  # вне ASCII -> ловушка
    ("\x00", None), ("\x7f", None), ("\x0b", None),            # управляющие
]

# --- B. Токенизация (maximal munch); WS/COMMENT пропущены ---
E = "ERROR"
TOKENIZE_CASES = [
    ("", []),
    (" \t\r\n   \n", []),
    ("0", [("INT", "0")]),
    ("00", [("INT", "0"), ("INT", "0")]),
    ("01", [("INT", "0"), ("INT", "1")]),
    ("1a", [("INT", "1"), ("IDENT", "a")]),
    ("-1", [("MINUS", "-"), ("INT", "1")]),
    ("a_b _x y1", [("IDENT", "a_b"), ("IDENT", "_x"), ("IDENT", "y1")]),
    ("function returns while if else assert assume invariant length",
     [("KW_FUNCTION", "function"), ("KW_RETURNS", "returns"), ("KW_WHILE", "while"),
      ("KW_IF", "if"), ("KW_ELSE", "else"), ("KW_ASSERT", "assert"),
      ("KW_ASSUME", "assume"), ("KW_INVARIANT", "invariant"), ("KW_LENGTH", "length")]),
    ("iffy whiles lengthx", [("IDENT", "iffy"), ("IDENT", "whiles"), ("IDENT", "lengthx")]),
    ("()[]{},;", [("LPAREN", "("), ("RPAREN", ")"), ("LBRACKET", "["), ("RBRACKET", "]"),
                  ("LBRACE", "{"), ("RBRACE", "}"), ("COMMA", ","), ("SEMI", ";")]),
    ("+ - * /", [("PLUS", "+"), ("MINUS", "-"), ("STAR", "*"), ("SLASH", "/")]),
    ("== != <= >= < > =", [("EQ", "=="), ("NEQ", "!="), ("LE", "<="), ("GE", ">="),
                           ("LT", "<"), ("GT", ">"), ("ASSIGN", "=")]),
    ("===", [("EQ", "=="), ("ASSIGN", "=")]),
    ("<<=>>=", [("LT", "<"), ("LE", "<="), ("GT", ">"), ("GE", ">=")]),
    ("a<=b", [("IDENT", "a"), ("LE", "<="), ("IDENT", "b")]),
    ("a!b", [("IDENT", "a"), (E, "!"), ("IDENT", "b")]),
    ("!", [(E, "!")]),
    # не-ASCII внутри комментария обрывает его: каждая буква -> ERROR (алфавит только ASCII)
    ("x // комментарий\ny",
     [("IDENT", "x")] + [(E, c) for c in "комментарий"] + [("IDENT", "y")]),
    ("x // comment\ny", [("IDENT", "x"), ("IDENT", "y")]),
    ("//c\r\nz", [("IDENT", "z")]),
    ("a//b", [("IDENT", "a")]),
    ("a/b", [("IDENT", "a"), ("SLASH", "/"), ("IDENT", "b")]),
    ("a / / b", [("IDENT", "a"), ("SLASH", "/"), ("SLASH", "/"), ("IDENT", "b")]),
    ("привет", [(E, c) for c in "привет"]),
    ("a€b", [("IDENT", "a"), (E, "€"), ("IDENT", "b")]),
    ("x\x00y", [("IDENT", "x"), (E, "\x00"), ("IDENT", "y")]),
    ("function f(a[]) returns r {\n  while (i < length(a)) { i = i + 1; }\n}",
     [("KW_FUNCTION", "function"), ("IDENT", "f"), ("LPAREN", "("), ("IDENT", "a"),
      ("LBRACKET", "["), ("RBRACKET", "]"), ("RPAREN", ")"), ("KW_RETURNS", "returns"),
      ("IDENT", "r"), ("LBRACE", "{"), ("KW_WHILE", "while"), ("LPAREN", "("),
      ("IDENT", "i"), ("LT", "<"), ("KW_LENGTH", "length"), ("LPAREN", "("),
      ("IDENT", "a"), ("RPAREN", ")"), ("RPAREN", ")"), ("LBRACE", "{"),
      ("IDENT", "i"), ("ASSIGN", "="), ("IDENT", "i"), ("PLUS", "+"), ("INT", "1"),
      ("SEMI", ";"), ("RBRACE", "}"), ("RBRACE", "}")]),
]


def run_all(dfa):
    """-> список (вид, вход, ожидалось, получено, ok)."""
    res = []
    for s, exp in ACCEPT_CASES:
        got = accepts(dfa, s)
        res.append(("accept", s, exp, got, got == exp))
    for s, exp in TOKENIZE_CASES:
        got = [(t.name, t.lexeme) for t in tokenize(dfa, s)]
        res.append(("tokenize", s, exp, got, got == exp))
    return res
