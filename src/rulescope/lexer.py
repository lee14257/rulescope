from dataclasses import dataclass
from typing import List


class LexError(ValueError):
    """Raised when a rule expression contains invalid syntax."""


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    pos: int


_TWO_CHAR_OPS = ("==", "!=", ">=", "<=")
_SINGLE_CHAR_OPS = (">", "<")

_KEYWORDS = {
    "and": "AND",
    "or": "OR",
    "not": "NOT",
    "true": "TRUE",
    "false": "FALSE",
    "null": "NULL",
    "none": "NULL",
}

_ESCAPES = {
    "n": "\n",
    "t": "\t",
    "\\": "\\",
    '"': '"',
    "'": "'",
}


def tokenize(source: str) -> List[Token]:
    tokens: List[Token] = []
    i = 0
    n = len(source)

    while i < n:
        c = source[i]

        if c.isspace():
            i += 1
            continue

        if c == "(":
            tokens.append(Token("LPAREN", "(", i))
            i += 1
            continue

        if c == ")":
            tokens.append(Token("RPAREN", ")", i))
            i += 1
            continue

        if c in ('"', "'"):
            tokens.append(_read_string(source, i))
            i = _string_end(source, i) + 1
            continue

        two = source[i : i + 2]
        if two in _TWO_CHAR_OPS:
            tokens.append(Token("OP", two, i))
            i += 2
            continue

        if c in _SINGLE_CHAR_OPS:
            tokens.append(Token("OP", c, i))
            i += 1
            continue

        if c.isdigit() or (c == "-" and i + 1 < n and source[i + 1].isdigit()):
            token, i = _read_number(source, i)
            tokens.append(token)
            continue

        if c.isalpha() or c == "_":
            j = i
            while j < n and (source[j].isalnum() or source[j] in ("_", ".")):
                j += 1
            word = source[i:j]
            kind = _KEYWORDS.get(word.lower(), "IDENT")
            tokens.append(Token(kind, word, i))
            i = j
            continue

        raise LexError("Unexpected character %r at position %d" % (c, i))

    tokens.append(Token("EOF", "", n))
    return tokens


def _read_string(source: str, start: int) -> Token:
    quote = source[start]
    i = start + 1
    n = len(source)
    buf = []
    while i < n and source[i] != quote:
        c = source[i]
        if c == "\\" and i + 1 < n:
            i += 1
            nxt = source[i]
            buf.append(_ESCAPES.get(nxt, "\\" + nxt))
        else:
            buf.append(c)
        i += 1
    if i >= n:
        raise LexError("Unterminated string literal at position %d" % start)
    return Token("STRING", "".join(buf), start)


def _string_end(source: str, start: int) -> int:
    quote = source[start]
    i = start + 1
    n = len(source)
    while i < n:
        if source[i] == "\\":
            i += 2
            continue
        if source[i] == quote:
            return i
        i += 1
    raise LexError("Unterminated string literal at position %d" % start)


def _read_number(source: str, start: int):
    i = start
    n = len(source)
    if source[i] == "-":
        i += 1
    while i < n and source[i].isdigit():
        i += 1
    if i < n and source[i] == ".":
        i += 1
        while i < n and source[i].isdigit():
            i += 1
    if i < n and source[i] in ("e", "E"):
        k = i + 1
        if k < n and source[k] in ("+", "-"):
            k += 1
        if k < n and source[k].isdigit():
            k += 1
            while k < n and source[k].isdigit():
                k += 1
            i = k
    return Token("NUMBER", source[start:i], start), i
