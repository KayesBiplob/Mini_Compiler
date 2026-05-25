"""
lexer.py – Lexical Analysis phase for MiniLang.

Grammar tokens
--------------
KEYWORDS  : int, float, if, else, while, for, return, void, string, print
OPERATORS : + - * / % = == != < > <= >= && ||
DELIMITERS: ( ) { } ; ,
LITERALS  : INTEGER, FLOAT, STRING
IDENT     : [a-zA-Z_][a-zA-Z0-9_]*
"""

import re
from dataclasses import dataclass
from typing import List


@dataclass
class Token:
    type: str
    value: object
    line: int

    def __repr__(self):
        return f"Token({self.type}, {self.value!r}, line={self.line})"


KEYWORDS = {
    "int", "float", "if", "else", "while", "for",
    "return", "void", "string", "print"
}

TOKEN_PATTERNS = [
    ("FLOAT",     r"\d+\.\d+"),
    ("INTEGER",   r"\d+"),
    ("STRING",    r'"[^"]*"'),
    ("IDENT",     r"[A-Za-z_]\w*"),
    ("LE",        r"<="),
    ("GE",        r">="),
    ("EQ",        r"=="),
    ("NEQ",       r"!="),
    ("AND",       r"&&"),
    ("OR",        r"\|\|"),
    ("LT",        r"<"),
    ("GT",        r">"),
    ("ASSIGN",    r"="),
    ("PLUS",      r"\+"),
    ("MINUS",     r"-"),
    ("STAR",      r"\*"),
    ("SLASH",     r"/"),
    ("PERCENT",   r"%"),
    ("LPAREN",    r"\("),
    ("RPAREN",    r"\)"),
    ("LBRACE",    r"\{"),
    ("RBRACE",    r"\}"),
    ("SEMICOLON", r";"),
    ("COMMA",     r","),
    ("NEWLINE",   r"\n"),
    ("SKIP",      r"[ \t\r]+"),
    ("COMMENT",   r"//[^\n]*"),
    ("MCOMMENT",  r"/\*.*?\*/"),
    ("MISMATCH",  r"."),
]

MASTER_RE = re.compile(
    "|".join(f"(?P<{name}>{pat})" for name, pat in TOKEN_PATTERNS),
    re.DOTALL
)


class Lexer:
    def __init__(self, source: str):
        self.source = source

    def tokenize(self) -> List[Token]:
        tokens: List[Token] = []
        line = 1

        for mo in MASTER_RE.finditer(self.source):
            kind  = mo.lastgroup
            value = mo.group()

            if kind in ("SKIP", "COMMENT", "MCOMMENT"):
                line += value.count("\n")
                continue
            if kind == "NEWLINE":
                line += 1
                continue
            if kind == "MISMATCH":
                raise SyntaxError(
                    f"Unexpected character {value!r} at line {line}"
                )

            if kind == "IDENT" and value in KEYWORDS:
                kind = value.upper()   # "for" -> "FOR", "print" -> "PRINT"

            if kind == "INTEGER":
                value = int(value)
            elif kind == "FLOAT":
                value = float(value)

            tokens.append(Token(kind, value, line))

        tokens.append(Token("EOF", None, line))
        return tokens
