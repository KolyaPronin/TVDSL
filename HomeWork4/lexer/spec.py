"""Спецификация токенов языка Funny.

Мини-диалект регулярных выражений:
  ab        конкатенация
  a|b       альтернатива
  a* a+ a?  замыкание Клини, одно-или-больше, необязательность
  (...)     группировка
  [a-z_]    класс символов, [^...] - отрицание
  .         любой ASCII-символ
  \\x        экранирование; \\n \\r \\t - управляющие символы
"""

# Алфавит фиксирован: ASCII, коды 0..127.
# Всё, что вне его (например 'я', 'é', '€'), сразу попадает в ловушку.
ALPHABET = [chr(i) for i in range(128)]

SPECIAL = set("()[]{}*+?|.\\")


def escape(s: str) -> str:
    """Экранирует спецсимволы, чтобы литерал можно было вставить в regex."""
    return "".join("\\" + c if c in SPECIAL else c for c in s)


# HW1 + расширение для полного Funny (funny.ru.md): типы, условия, кванторы.
KEYWORDS = [
    "function", "returns", "requires", "ensures", "uses",
    "while", "invariant", "if", "else", "assert", "assume",
    "length", "int", "true", "false",
    "not", "and", "or", "forall", "exists",
]

# (имя токена, регулярное выражение, skip?)
# Порядок = приоритет при совпадении одной и той же строки.
TOKENS = (
    [(f"KW_{kw.upper()}", escape(kw), False) for kw in KEYWORDS]
    + [
        ("IDENT", r"[a-zA-Z_][a-zA-Z0-9_]*", False),
        ("INT", r"0|[1-9][0-9]*", False),
        ("WS", r"[ \t\r\n]+", True),
        ("COMMENT", r"//[^\r\n]*", True),
        ("EQ", r"==", False),
        ("NEQ", r"!=", False),
        ("LE", r"<=", False),
        ("GE", r">=", False),
        ("LT", r"<", False),
        ("GT", r">", False),
        ("ASSIGN", r"=", False),
        ("PLUS", r"\+", False),
        ("MINUS", r"-", False),
        ("STAR", r"\*", False),
        ("SLASH", r"/", False),
        ("LPAREN", r"\(", False),
        ("RPAREN", r"\)", False),
        ("LBRACKET", r"\[", False),
        ("RBRACKET", r"\]", False),
        ("LBRACE", r"\{", False),
        ("RBRACE", r"\}", False),
        ("COMMA", r",", False),
        ("SEMI", r";", False),
        ("COLON", r":", False),
        ("BAR", r"\|", False),
        ("ARROW", r"->", False),
        ("FATARROW", r"=>", False),
    ]
)

TOKEN_NAMES = [name for name, _, _ in TOKENS]
SKIP = {name for name, _, skip in TOKENS if skip}
