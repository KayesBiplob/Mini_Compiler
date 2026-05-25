"""
parser_.py – Syntax Analysis / Parser for MiniLang.

Grammar (BNF)
─────────────────────────────────────────────────────
program        → func_decl*
func_decl      → type IDENT '(' params ')' block
params         → (type IDENT (',' type IDENT)*)?
block          → '{' stmt* '}'
stmt           → var_decl
               | assign_stmt
               | if_stmt
               | while_stmt
               | for_stmt
               | return_stmt
               | print_stmt
               | func_call_stmt
var_decl       → type IDENT ';'
assign_stmt    → IDENT '=' expr ';'
if_stmt        → 'if' '(' expr ')' block ('else' block)?
while_stmt     → 'while' '(' expr ')' block
for_stmt       → 'for' '(' IDENT '=' expr ';' expr ';' IDENT '=' expr ')' block
return_stmt    → 'return' expr? ';'
print_stmt     → 'print' '(' expr ')' ';'
func_call_stmt → IDENT '(' args ')' ';'
expr           → or_expr
or_expr        → and_expr ('||' and_expr)*
and_expr       → rel_expr ('&&' rel_expr)*
rel_expr       → add_expr (relop add_expr)?
relop          → '<' | '>' | '<=' | '>=' | '==' | '!='
add_expr       → mul_expr (('+' | '-') mul_expr)*
mul_expr       → unary   (('*' | '/' | '%') unary)*
unary          → '-' unary | primary
primary        → INTEGER | FLOAT | STRING
               | IDENT '(' args ')'    (function call expr)
               | IDENT
               | '(' expr ')'
args           → (expr (',' expr)*)?
type           → 'int' | 'float' | 'void' | 'string'
"""

from typing import List
from lexer import Token
from ast_nodes import (
    Program, FuncDecl, Block, VarDecl, Assign,
    IfStmt, WhileStmt, ForStmt,
    ReturnStmt, PrintStmt, FuncCall, FuncCallExpr,
    BinOp, UnaryOp, Num, Var, StringLiteral
)

TYPE_TOKENS = {"INT", "FLOAT", "VOID", "STRING"}


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos    = 0

    # ── helpers ───────────────────────────────────────────────────────────────

    def peek(self) -> Token:
        return self.tokens[self.pos]

    def advance(self) -> Token:
        t = self.tokens[self.pos]
        self.pos += 1
        return t

    def expect(self, ttype: str) -> Token:
        t = self.peek()
        if t.type != ttype:
            raise SyntaxError(
                f"Expected {ttype!r} but got {t.type!r} ({t.value!r}) "
                f"at line {t.line}"
            )
        return self.advance()

    def match(self, *ttypes) -> bool:
        return self.peek().type in ttypes

    # ── top level ─────────────────────────────────────────────────────────────

    def parse(self) -> Program:
        funcs = []
        while not self.match("EOF"):
            funcs.append(self.parse_func_decl())
        return Program(funcs)

    def parse_func_decl(self) -> FuncDecl:
        ret_type = self.parse_type()
        name     = self.expect("IDENT").value
        self.expect("LPAREN")
        params = self.parse_params()
        self.expect("RPAREN")
        body = self.parse_block()
        return FuncDecl(ret_type, name, params, body)

    def parse_params(self):
        params = []
        if not self.match("RPAREN"):
            ptype = self.parse_type()
            pname = self.expect("IDENT").value
            params.append((ptype, pname))
            while self.match("COMMA"):
                self.advance()
                ptype = self.parse_type()
                pname = self.expect("IDENT").value
                params.append((ptype, pname))
        return params

    def parse_type(self) -> str:
        t = self.peek()
        if t.type not in TYPE_TOKENS:
            raise SyntaxError(
                f"Expected a type keyword but got {t.type!r} at line {t.line}"
            )
        return self.advance().value

    def parse_block(self) -> Block:
        self.expect("LBRACE")
        stmts = []
        while not self.match("RBRACE", "EOF"):
            stmts.append(self.parse_stmt())
        self.expect("RBRACE")
        return Block(stmts)

    # ── statements ────────────────────────────────────────────────────────────

    def parse_stmt(self):
        t = self.peek()

        if t.type in TYPE_TOKENS:
            return self.parse_var_decl()
        if t.type == "IF":
            return self.parse_if()
        if t.type == "WHILE":
            return self.parse_while()
        if t.type == "FOR":
            return self.parse_for()
        if t.type == "RETURN":
            return self.parse_return()
        if t.type == "PRINT":
            return self.parse_print()
        if t.type == "IDENT":
            # look ahead: IDENT '(' → function call statement
            if self.pos + 1 < len(self.tokens) and self.tokens[self.pos + 1].type == "LPAREN":
                return self.parse_func_call_stmt()
            return self.parse_assign()

        raise SyntaxError(f"Unexpected token {t.type!r} ({t.value!r}) at line {t.line}")

    def parse_var_decl(self) -> VarDecl:
        var_type = self.parse_type()
        name     = self.expect("IDENT").value
        self.expect("SEMICOLON")
        return VarDecl(var_type, name)

    def parse_assign(self) -> Assign:
        name = self.expect("IDENT").value
        self.expect("ASSIGN")
        expr = self.parse_expr()
        self.expect("SEMICOLON")
        return Assign(name, expr)

    def parse_if(self) -> IfStmt:
        self.expect("IF")
        self.expect("LPAREN")
        cond = self.parse_expr()
        self.expect("RPAREN")
        then_block = self.parse_block()
        else_block = None
        if self.match("ELSE"):
            self.advance()
            else_block = self.parse_block()
        return IfStmt(cond, then_block, else_block)

    def parse_while(self) -> WhileStmt:
        self.expect("WHILE")
        self.expect("LPAREN")
        cond = self.parse_expr()
        self.expect("RPAREN")
        body = self.parse_block()
        return WhileStmt(cond, body)

    def parse_for(self) -> ForStmt:
        """for ( IDENT = expr ; expr ; IDENT = expr ) block"""
        self.expect("FOR")
        self.expect("LPAREN")

        # init: IDENT = expr
        init_name = self.expect("IDENT").value
        self.expect("ASSIGN")
        init_expr = self.parse_expr()
        init = Assign(init_name, init_expr)
        self.expect("SEMICOLON")

        # condition
        cond = self.parse_expr()
        self.expect("SEMICOLON")

        # update: IDENT = expr
        upd_name = self.expect("IDENT").value
        self.expect("ASSIGN")
        upd_expr = self.parse_expr()
        update = Assign(upd_name, upd_expr)

        self.expect("RPAREN")
        body = self.parse_block()
        return ForStmt(init, cond, update, body)

    def parse_return(self) -> ReturnStmt:
        self.expect("RETURN")
        expr = None
        if not self.match("SEMICOLON"):
            expr = self.parse_expr()
        self.expect("SEMICOLON")
        return ReturnStmt(expr)

    def parse_print(self) -> PrintStmt:
        self.expect("PRINT")
        self.expect("LPAREN")
        expr = self.parse_expr()
        self.expect("RPAREN")
        self.expect("SEMICOLON")
        return PrintStmt(expr)

    def parse_func_call_stmt(self) -> FuncCall:
        name = self.expect("IDENT").value
        self.expect("LPAREN")
        args = self.parse_args()
        self.expect("RPAREN")
        self.expect("SEMICOLON")
        return FuncCall(name, args)

    def parse_args(self):
        args = []
        if not self.match("RPAREN"):
            args.append(self.parse_expr())
            while self.match("COMMA"):
                self.advance()
                args.append(self.parse_expr())
        return args

    # ── expressions ───────────────────────────────────────────────────────────

    def parse_expr(self):
        return self.parse_or()

    def parse_or(self):
        left = self.parse_and()
        while self.match("OR"):
            op    = self.advance().value
            right = self.parse_and()
            left  = BinOp(op, left, right)
        return left

    def parse_and(self):
        left = self.parse_rel()
        while self.match("AND"):
            op    = self.advance().value
            right = self.parse_rel()
            left  = BinOp(op, left, right)
        return left

    def parse_rel(self):
        left = self.parse_add()
        if self.match("LT", "GT", "LE", "GE", "EQ", "NEQ"):
            op    = self.advance().value
            right = self.parse_add()
            return BinOp(op, left, right)
        return left

    def parse_add(self):
        left = self.parse_mul()
        while self.match("PLUS", "MINUS"):
            op    = self.advance().value
            right = self.parse_mul()
            left  = BinOp(op, left, right)
        return left

    def parse_mul(self):
        left = self.parse_unary()
        while self.match("STAR", "SLASH", "PERCENT"):
            op    = self.advance().value
            right = self.parse_unary()
            left  = BinOp(op, left, right)
        return left

    def parse_unary(self):
        if self.match("MINUS"):
            op      = self.advance().value
            operand = self.parse_unary()
            return UnaryOp(op, operand)
        return self.parse_primary()

    def parse_primary(self):
        t = self.peek()

        if t.type == "INTEGER":
            self.advance()
            return Num(t.value)

        if t.type == "FLOAT":
            self.advance()
            return Num(t.value)

        if t.type == "STRING":
            self.advance()
            return StringLiteral(t.value)

        if t.type == "IDENT":
            # check for function call expression: IDENT '(' args ')'
            if self.pos + 1 < len(self.tokens) and self.tokens[self.pos + 1].type == "LPAREN":
                name = self.advance().value
                self.expect("LPAREN")
                args = self.parse_args()
                self.expect("RPAREN")
                return FuncCallExpr(name, args)
            self.advance()
            return Var(t.value)

        if t.type == "LPAREN":
            self.advance()
            expr = self.parse_expr()
            self.expect("RPAREN")
            return expr

        raise SyntaxError(
            f"Unexpected token {t.type!r} ({t.value!r}) in expression at line {t.line}"
        )
