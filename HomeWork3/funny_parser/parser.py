"""Парсер Funny: LL(1) рекурсивный спуск + режим паники.

Грамматика и все отклонения: grammar.txt.
Восстановление после ошибок:
  * "мягкое" ожидание (';' ')' ']' '}'): ошибка записывается, токен как бы
    вставляется, разбор идёт дальше без пропуска текста;
  * "жёсткая" ошибка в операторе: режим паники - пропуск до ';' (съедается),
    до '}' / начала оператора (не съедаются); оператор заменяется ErrorNode;
  * ошибка в заголовке функции: пропуск до конца ближайшего сбалансированного
    блока {...} либо до следующего 'function';
  * на одном и том же токене сообщение выдаётся один раз (нет каскада);
  * каждая итерация циклов съедает >= 1 токена - зацикливание невозможно.
"""
from .nodes import *  # noqa: F401,F403
from .nodes import (Module, Function, Formula, VarDef, LocalVarDef, Assign, ArrayAssign,
                    If, While, Block, Assert, Assume, Num, Var, Index, Call, Unary, BinOp,
                    BoolLit, Compare, Not, Logic, Quantifier, FormulaRef, ErrorNode, ExprCond)

EXPR_START = {"IDENT", "INT", "MINUS", "LPAREN", "KW_LENGTH"}
CMP = {"EQ", "NEQ", "LT", "GT", "LE", "GE"}
EXPR_CONT = {"PLUS", "MINUS", "STAR", "SLASH"} | CMP
STMT_START = {"KW_IF", "KW_WHILE", "KW_ASSERT", "KW_ASSUME", "LBRACE"}

_PRETTY = {
    "LPAREN": "'('", "RPAREN": "')'", "LBRACKET": "'['", "RBRACKET": "']'",
    "LBRACE": "'{'", "RBRACE": "'}'", "COMMA": "','", "SEMI": "';'", "COLON": "':'",
    "BAR": "'|'", "ASSIGN": "'='", "FATARROW": "'=>'", "ARROW": "'->'",
    "EQ": "'=='", "NEQ": "'!='", "LE": "'<='", "GE": "'>='", "LT": "'<'", "GT": "'>'",
    "PLUS": "'+'", "MINUS": "'-'", "STAR": "'*'", "SLASH": "'/'",
    "IDENT": "идентификатор", "INT": "число", "EOF": "конец файла",
}


def pretty_tok(name):
    if name in _PRETTY:
        return _PRETTY[name]
    if name.startswith("KW_"):
        return "'" + name[3:].lower() + "'"
    return name


def describe(tok):
    return "конец файла" if tok.name == "EOF" else f"'{tok.lexeme}'"


def P(tok):
    return (tok.line, tok.col)


class Diagnostic:
    def __init__(self, line, col, message, kind="syntax"):
        self.line, self.col, self.message, self.kind = line, col, message, kind

    def __repr__(self):
        return f"{self.line}:{self.col}: {self.message}"


class ParseError(Exception):
    def __init__(self, msg, tok, idx):
        super().__init__(msg)
        self.msg, self.tok, self.idx = msg, tok, idx


class Parser:
    def __init__(self, tokens, strict_predicates=False, lenient_conditions=False):
        self.toks = tokens          # заканчивается токеном EOF
        self.i = 0
        self.errors = []
        self._seen = set()
        self.strict = strict_predicates
        # HW3: выражение на месте условия не синтаксическая ошибка, а ExprCond
        # (тип проверит семантика: "условие должно быть логическим, получен int")
        self.lenient = lenient_conditions

    # ---------- утилиты ----------
    @property
    def t(self):
        return self.toks[self.i]

    def at(self, *names):
        return self.t.name in names

    def advance(self):
        tok = self.toks[self.i]
        if tok.name != "EOF":
            self.i += 1
        return tok

    def match(self, name):
        return self.advance() if self.t.name == name else None

    def fail(self, msg):
        raise ParseError(msg, self.t, self.i)

    def _report(self, msg, tok, idx):
        if idx in self._seen:
            return
        self._seen.add(idx)
        self.errors.append(Diagnostic(tok.line, tok.col, msg))

    def expect(self, name, what=None, soft=False, opened=None):
        if self.t.name == name:
            return self.advance()
        msg = f"ожидалось {what or pretty_tok(name)}, найдено {describe(self.t)}"
        if opened is not None:
            msg += f" (парная '{opened.lexeme}' открыта в {opened.line}:{opened.col})"
        if soft:
            self._report(msg, self.t, self.i)
            return None
        self.fail(msg)

    # ---------- модуль ----------
    def parse_module(self):
        items, first = [], self.t
        while not self.at("EOF"):
            start = self.i
            try:
                items.append(self.top_item())
            except ParseError as e:
                self._report(e.msg, e.tok, e.idx)
                items.append(ErrorNode(e.msg, pos=P(e.tok)))
                self.sync_top()
            except RecursionError:
                self._report("слишком глубокая вложенность", self.t, self.i)
                items.append(ErrorNode("слишком глубокая вложенность", pos=P(self.t)))
                self.sync_top()
            if self.i == start:
                self.advance()
        if not items:
            self.errors.append(Diagnostic(first.line, first.col,
                                          "пустая программа: ожидалось определение функции или формулы"))
        return Module(items, pos=(1, 1))

    def sync_top(self):
        depth, first = 0, True
        while not self.at("EOF"):
            n = self.t.name
            if n == "KW_FUNCTION" and depth == 0 and not first:
                return
            first = False
            if n == "LBRACE":
                depth += 1
            elif n == "RBRACE":
                depth -= 1
                self.advance()
                if depth <= 0:
                    return
                continue
            self.advance()

    def top_item(self):
        self.match("KW_FUNCTION")  # необязательный префикс (отклонение, см. grammar.txt)
        name = self.expect("IDENT", "имя функции или формулы")
        self.expect("LPAREN", "'(' после имени")
        params = [] if self.at("RPAREN") else self.var_def_list()
        self.expect("RPAREN", "')' после параметров")
        if self.match("FATARROW"):
            body = self.predicate()
            self.match("SEMI")   # в примерах курса формула заканчивается ';'
            return Formula(name.lexeme, params, body, pos=P(name))
        return self.function_rest(name, params)

    def function_rest(self, name, params):
        requires = self.predicate() if self.match("KW_REQUIRES") else None
        self.expect("KW_RETURNS", "'returns' (или 'requires') после параметров")
        returns = self.var_def_list()
        ensures = self.predicate() if self.match("KW_ENSURES") else None
        uses = self.local_def_list() if self.match("KW_USES") else []
        body = self.statement()
        return Function(name.lexeme, params, requires, returns, ensures, uses, body, pos=P(name))

    def type_ref(self):
        if not self.at("KW_INT"):
            self.fail(f"ожидался тип 'int' или 'int[]', найдено {describe(self.t)}")
        self.advance()
        if self.match("LBRACKET"):
            self.expect("RBRACKET", "']' (тип 'int[]')")
            return "int[]"
        return "int"

    def var_def(self):
        name = self.expect("IDENT", "имя переменной")
        self.expect("COLON", "':' и тип после имени переменной")
        return VarDef(name.lexeme, self.type_ref(), pos=P(name))

    def var_def_list(self):
        items = [self.var_def()]
        while self.match("COMMA"):
            items.append(self.var_def())
        return items

    def local_def_list(self):
        items = []
        while True:
            name = self.expect("IDENT", "имя локальной переменной")
            typ = None
            if self.match("COLON"):
                typ = self.type_ref()
            items.append(LocalVarDef(name.lexeme, typ, pos=P(name)))
            if not self.match("COMMA"):
                return items

    # ---------- операторы ----------
    def statement(self):
        try:
            return self._statement()
        except ParseError as e:
            self._report(e.msg, e.tok, e.idx)
            self.sync_stmt()
            return ErrorNode(e.msg, pos=P(e.tok))

    def sync_stmt(self):
        while not self.at("EOF"):
            n = self.t.name
            if n == "SEMI":
                self.advance()
                return
            if n == "RBRACE" or n == "KW_ELSE" or n in STMT_START:
                return
            self.advance()

    def _statement(self):
        tok, n = self.t, self.t.name
        if n == "KW_IF":
            self.advance()
            op = self.expect("LPAREN", "'(' после 'if'")
            cond = self.condition()
            self.expect("RPAREN", "')' после условия", soft=True, opened=op)
            then = self.statement()
            els = self.statement() if self.match("KW_ELSE") else None
            return If(cond, then, els, pos=P(tok))
        if n == "KW_WHILE":
            self.advance()
            op = self.expect("LPAREN", "'(' после 'while'")
            cond = self.condition()
            self.expect("RPAREN", "')' после условия", soft=True, opened=op)
            inv = self.predicate() if self.match("KW_INVARIANT") else None
            return While(cond, inv, self.statement(), pos=P(tok))
        if n == "LBRACE":
            return self.block()
        if n in ("KW_ASSERT", "KW_ASSUME"):
            self.advance()
            pred = self.predicate()
            self.expect("SEMI", "';' после предиката", soft=True)
            return (Assert if n == "KW_ASSERT" else Assume)(pred, pos=P(tok))
        if n == "IDENT":
            return self.assignment()
        self.fail(f"ожидался оператор, найдено {describe(tok)}")

    def block(self):
        op = self.advance()  # '{'
        stmts = []
        while not self.at("RBRACE", "EOF"):
            before = self.i
            stmts.append(self.statement())
            if self.i == before:
                self.advance()
        self.expect("RBRACE", "'}' (блок не закрыт)", soft=True, opened=op)
        return Block(stmts, pos=P(op))

    def assignment(self):
        name = self.advance()
        lv = Var(name.lexeme, pos=P(name))
        if self.at("LBRACKET"):
            target = self.index_chain(lv)
            self.expect("ASSIGN", "'=' в присваивании элемента массива")
            value = self.expr()
            self.expect("SEMI", "';' в конце присваивания", soft=True)
            return ArrayAssign(target, value, pos=P(name))
        targets = [lv]
        while self.match("COMMA"):
            t2 = self.expect("IDENT", "имя переменной в списке присваивания")
            targets.append(Var(t2.lexeme, pos=P(t2)))
        if len(targets) == 1 and self.at("LPAREN"):
            self.fail("вызов функции как оператор не поддерживается: используйте 'x = f(...);'")
        self.expect("ASSIGN", "'=' в присваивании")
        vtok = self.t
        value = self.expr()
        if len(targets) > 1 and not isinstance(value, Call):
            raise ParseError("присваивание нескольким переменным требует вызова функции справа",
                             vtok, self.i)
        self.expect("SEMI", "';' в конце присваивания", soft=True)
        return Assign(targets, value, pos=P(name))

    # ---------- выражения ----------
    def expr(self):
        left = self.term()
        while self.at("PLUS", "MINUS"):
            op = self.advance()
            left = BinOp(op.lexeme, left, self.term(), pos=P(op))
        return left

    def term(self):
        left = self.unary()
        while self.at("STAR", "SLASH"):
            op = self.advance()
            left = BinOp(op.lexeme, left, self.unary(), pos=P(op))
        return left

    def unary(self):
        if self.at("MINUS"):
            op = self.advance()
            return Unary("-", self.unary(), pos=P(op))
        return self.primary()

    def index_chain(self, base):
        while self.at("LBRACKET"):
            op = self.advance()
            idx = self.expr()
            self.expect("RBRACKET", "']'", soft=True, opened=op)
            base = Index(base, idx, pos=P(op))
        return base

    def call_args(self, name_tok):
        op = self.advance()  # '('
        args = []
        if not self.at("RPAREN"):
            args.append(self.expr())
            while self.match("COMMA"):
                args.append(self.expr())
        self.expect("RPAREN", "')' после аргументов", soft=True, opened=op)
        return Call(name_tok.lexeme, args, pos=P(name_tok))

    def primary(self):
        tok, n = self.t, self.t.name
        if n == "INT":
            self.advance()
            return Num(int(tok.lexeme), pos=P(tok))
        if n == "IDENT":
            self.advance()
            if self.at("LPAREN"):
                return self.call_args(tok)
            return self.index_chain(Var(tok.lexeme, pos=P(tok)))
        if n == "KW_LENGTH":
            self.advance()
            if not self.at("LPAREN"):
                self.fail(f"'length' - встроенная функция, ожидалась '(', найдено {describe(self.t)}")
            return self.call_args(tok)
        if n == "LPAREN":
            op = self.advance()
            e = self.expr()
            self.expect("RPAREN", "')'", soft=True, opened=op)
            return e
        self.fail(f"ожидалось выражение, найдено {describe(tok)}")

    # ---------- условия и предикаты ----------
    def condition(self):
        return self.bool_expr(False)

    def predicate(self):
        return self.bool_expr(True)

    def bool_expr(self, pred):
        if pred and self.strict:
            return self.or_(pred)          # strict: '->' в предикатах запрещена (как в EBNF спецификации)
        return self.impl(pred)

    def impl(self, pred):
        left = self.or_(pred)
        if self.at("ARROW"):
            op = self.advance()
            return Logic("->", left, self.impl(pred), pos=P(op))   # правоассоциативна
        return left

    def or_(self, pred):
        left = self.and_(pred)
        while self.at("KW_OR"):
            op = self.advance()
            left = Logic("or", left, self.and_(pred), pos=P(op))
        return left

    def and_(self, pred):
        left = self.not_(pred)
        while self.at("KW_AND"):
            op = self.advance()
            left = Logic("and", left, self.not_(pred), pos=P(op))
        return left

    def not_(self, pred):
        if self.at("KW_NOT"):
            op = self.advance()
            return Not(self.not_(pred), pos=P(op))
        return self.bprimary(pred)

    def paren_is_expr(self):
        """self.t = '('. Скобка открывает выражение (а не условие), если
        после парной ')' идёт арифметический оператор или сравнение."""
        depth, j = 0, self.i
        while j < len(self.toks):
            n = self.toks[j].name
            if n == "LPAREN":
                depth += 1
            elif n == "RPAREN":
                depth -= 1
                if depth == 0:
                    nxt = self.toks[j + 1].name if j + 1 < len(self.toks) else "EOF"
                    return nxt in EXPR_CONT
            elif n == "EOF":
                return False
            j += 1
        return False

    def bprimary(self, pred):
        tok, n = self.t, self.t.name
        if n in ("KW_TRUE", "KW_FALSE"):
            self.advance()
            return BoolLit(n == "KW_TRUE", pos=P(tok))
        if n in ("KW_FORALL", "KW_EXISTS"):
            if not pred:
                self.fail("кванторы допустимы только в предикатах "
                          "(requires/ensures/invariant/assert/assume/формулы), не в условиях if/while")
            return self.quantifier()
        if n == "LPAREN" and not self.paren_is_expr():
            op = self.advance()
            inner = self.bool_expr(pred)
            self.expect("RPAREN", "')'", soft=True, opened=op)
            return inner
        if n in EXPR_START:
            left = self.expr()
            if self.t.name in CMP:
                op = self.advance()
                return Compare(op.lexeme, left, self.expr(), pos=P(tok))
            if isinstance(left, Call) and pred:
                return FormulaRef(left.name, left.args, pos=P(tok))
            if self.lenient:
                return ExprCond(left, pos=P(tok))
            if isinstance(left, Call):
                self.fail("ссылки на формулы допустимы только в предикатах; "
                          f"в условии ожидался оператор сравнения, найдено {describe(self.t)}")
            self.fail("ожидался оператор сравнения (==, !=, <, >, <=, >=), "
                      f"найдено {describe(self.t)}")
        self.fail(f"ожидалось условие, найдено {describe(tok)}")

    def quantifier(self):
        kw = self.advance()
        self.expect("LPAREN", f"'(' после '{kw.lexeme}'")
        v = self.var_def()
        self.expect("BAR", "'|' после переменной квантора")
        body = self.predicate()
        self.expect("RPAREN", "')' в конце квантора")
        return Quantifier(kw.lexeme, v, body, pos=P(kw))
