from dataclasses import dataclass
from typing import Any, List, Union

from .lexer import Token, tokenize


class ParseError(ValueError):
    """Raised when a rule expression is not grammatically valid."""


@dataclass(frozen=True)
class Comparison:
    field: str
    operator: str
    expected: Any


@dataclass(frozen=True)
class And:
    left: "Node"
    right: "Node"


@dataclass(frozen=True)
class Or:
    left: "Node"
    right: "Node"


@dataclass(frozen=True)
class Not:
    operand: "Node"


Node = Union[Comparison, And, Or, Not]


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Token:
        return self.tokens[self.pos]

    def advance(self) -> Token:
        token = self.tokens[self.pos]
        self.pos += 1
        return token

    def expect(self, kind: str) -> Token:
        token = self.peek()
        if token.kind != kind:
            raise ParseError(
                "Expected %s but found %r at position %d"
                % (kind, token.value, token.pos)
            )
        return self.advance()

    def parse(self) -> Node:
        node = self.parse_or()
        self.expect("EOF")
        return node

    def parse_or(self) -> Node:
        left = self.parse_and()
        while self.peek().kind == "OR":
            self.advance()
            right = self.parse_and()
            left = Or(left, right)
        return left

    def parse_and(self) -> Node:
        left = self.parse_not()
        while self.peek().kind == "AND":
            self.advance()
            right = self.parse_not()
            left = And(left, right)
        return left

    def parse_not(self) -> Node:
        if self.peek().kind == "NOT":
            self.advance()
            return Not(self.parse_not())
        return self.parse_primary()

    def parse_primary(self) -> Node:
        if self.peek().kind == "LPAREN":
            self.advance()
            node = self.parse_or()
            self.expect("RPAREN")
            return node
        return self.parse_comparison()

    def parse_comparison(self) -> Comparison:
        field = self.expect("IDENT")
        operator = self.expect("OP")
        value = self.parse_literal()
        return Comparison(field.value, operator.value, value)

    def parse_literal(self) -> Any:
        token = self.peek()
        if token.kind == "NUMBER":
            self.advance()
            text = token.value
            if "." in text or "e" in text or "E" in text:
                return float(text)
            return int(text)
        if token.kind == "STRING":
            self.advance()
            return token.value
        if token.kind == "TRUE":
            self.advance()
            return True
        if token.kind == "FALSE":
            self.advance()
            return False
        if token.kind == "NULL":
            self.advance()
            return None
        raise ParseError(
            "Expected a literal (number, string, true, false, null) but found %r at position %d"
            % (token.value, token.pos)
        )


def parse(source: str) -> Node:
    return Parser(tokenize(source)).parse()
