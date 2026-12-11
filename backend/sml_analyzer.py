#!/usr/bin/env python3
"""Syntax and static-semantic analyzer for the SML grammar in the supplied references."""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Optional, Sequence


KEYWORDS = {
    "let", "const", "fn", "return", "if", "else", "for", "while", "break",
    "continue", "input", "print", "assert", "as", "import",
}
PRIMITIVES = {"int", "float", "bool", "text"}
DIMENSIONS = {"Length", "Mass", "Time", "Force"}
NOISE_WORDS = {"to", "then", "do"}
RESERVED = KEYWORDS | PRIMITIVES | DIMENSIONS | NOISE_WORDS | {"true", "false"}
IDENTIFIER_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")
NUMBER_RE = re.compile(r"(?:0|[1-9][0-9]*)(?:\.[0-9]+)?\Z")
DIGITS_RE = re.compile(r"[0-9]+\Z")


class AnalysisError(Exception):
    def __init__(self, phase: str, line: int, message: str, column: int = 1):
        super().__init__(message)
        self.phase = phase
        self.line = line
        self.column = column
        self.message = message
        self.grammars: list[str] = []
        self.parser_output: Optional[dict[str, object]] = None
        self.semantics_output: Optional[dict[str, object]] = None
        self.errors: list[AnalysisError] = []

    def __str__(self) -> str:
        return f"{self.phase} error at line {self.line}, column {self.column}: {self.message}"


class _DependentError(Exception):
    """Skip a check whose input already has a reported semantic error."""


@dataclass(frozen=True)
class Token:
    kind: str
    text: str
    line: int
    column: int
    start: int
    end: int


def lex(source: str) -> list[Token]:
    allowed_symbols = set('.+-*/%^<>=!&|(){}[];:,"_ \t\r\n')
    for index, character in enumerate(source):
        if not (character.isascii() and (character.isalnum() or character in allowed_symbols)):
            prefix = source[:index]
            error_line = len(re.findall(r"\r\n|\r|\n", prefix)) + 1
            error_column = index - max(prefix.rfind("\n"), prefix.rfind("\r"))
            raise AnalysisError("Lexical", error_line, f"character {character!r} is not part of the SML character set", error_column)
    tokens: list[Token] = []
    i = 0
    line = 1
    column = 1
    multi = ("++", "--", "+=", "-=", "*=", "/=", "==", "!=", "<=", ">=", "&&", "||")
    singles = set("+-*/%^=!<>(){}[];,:")

    def advance(text: str) -> None:
        nonlocal line, column
        count = len(re.findall(r"\r\n|\r|\n", text))
        if count:
            line += count
            last_newline = max(text.rfind("\n"), text.rfind("\r"))
            column = len(text[last_newline + 1:]) + 1
        else:
            column += len(text)

    while i < len(source):
        ch = source[i]
        if ch in " \t\r\n":
            if source.startswith("\r\n", i):
                advance("\r\n")
                i += 2
                continue
            advance(ch)
            i += 1
            continue
        if source.startswith("//", i):
            end = i
            while end < len(source) and source[end] not in "\r\n":
                end += 1
            advance(source[i:end])
            i = end
            continue
        if source.startswith("/*", i):
            start_line, start_column = line, column
            end = source.find("*/", i + 2)
            if end < 0:
                raise AnalysisError("Syntax", start_line, "unterminated block comment", start_column)
            text = source[i:end + 2]
            advance(text)
            i = end + 2
            continue
        start, start_line, start_column = i, line, column
        if ch == '"':
            i += 1
            while i < len(source) and source[i] != '"':
                if source[i] in "\r\n":
                    raise AnalysisError("Syntax", start_line, "string literal cannot contain a line break", start_column)
                i += 1
            if i >= len(source):
                raise AnalysisError("Syntax", start_line, "unterminated string literal", start_column)
            i += 1
            text = source[start:i]
            allowed_symbols = set(".+-*/%^<>=!&|(){}[];:,\"_")
            for character in text[1:-1]:
                if not (character.isascii() and (character.isalnum() or character in " \t" or character in allowed_symbols)):
                    raise AnalysisError("Syntax", start_line, f"invalid character {character!r} in string literal", start_column)
            tokens.append(Token("STRING", text, start_line, start_column, start, i))
            advance(text)
            continue
        if ch.isascii() and ch.isalpha():
            i += 1
            while i < len(source) and source[i].isascii() and (source[i].isalnum() or source[i] == "_"):
                i += 1
            text = source[start:i]
            kind = "RESERVED" if text in RESERVED else "IDENT"
            tokens.append(Token(kind, text, start_line, start_column, start, i))
            advance(text)
            continue
        if ch.isascii() and ch.isdigit():
            i += 1
            while i < len(source) and source[i].isascii() and source[i].isdigit():
                i += 1
            if i < len(source) and source[i] == ".":
                i += 1
                while i < len(source) and source[i].isascii() and source[i].isdigit():
                    i += 1
            text = source[start:i]
            tokens.append(Token("NUMBER", text, start_line, start_column, start, i))
            advance(text)
            continue
        matched = next((op for op in multi if source.startswith(op, i)), None)
        if matched:
            i += len(matched)
            tokens.append(Token("SYMBOL", matched, start_line, start_column, start, i))
            advance(matched)
            continue
        if ch in singles:
            i += 1
            tokens.append(Token("SYMBOL", ch, start_line, start_column, start, i))
            advance(ch)
            continue
        raise AnalysisError("Syntax", line, f"unexpected character {ch!r}", column)

    tokens.append(Token("EOF", "<end of input>", line, column, len(source), len(source)))
    return tokens


@dataclass
class UnitSyntax:
    factors: list[tuple[str, int, int]]
    line: int


@dataclass
class Node:
    kind: str
    line: int
    value: object = None
    children: list["Node"] = field(default_factory=list)
    extra: dict[str, object] = field(default_factory=dict)


class Parser:
    def __init__(self, tokens: Sequence[Token], source: str):
        self.tokens = tokens
        self.source = source
        self.pos = 0
        self.productions: list[str] = []
        self.program = Node("program", 1)
        self.errors: list[AnalysisError] = []

    @property
    def token(self) -> Token:
        return self.tokens[self.pos]

    def fail(self, message: str, token: Optional[Token] = None) -> None:
        t = token or self.token
        raise AnalysisError("Syntax", t.line, message, t.column)

    def at(self, text: str) -> bool:
        return self.token.text == text

    def take(self, text: str) -> Token:
        if not self.at(text):
            self.fail(f"expected {text!r}, found {self.token.text!r}")
        result = self.token
        self.pos += 1
        return result

    def match(self, text: str) -> Optional[Token]:
        if self.at(text):
            result = self.token
            self.pos += 1
            return result
        return None

    def identifier(self, role: str = "identifier") -> Token:
        if self.token.kind != "IDENT":
            self.fail(f"expected {role}, found {self.token.text!r}")
        result = self.token
        self.pos += 1
        return result

    def parse(self) -> Node:
        self.productions.append("Program ::= { FunctionDeclaration | Statement }")
        self.program = Node("program", 1)
        while self.token.kind != "EOF":
            start = self.pos
            try:
                if self.at("fn"):
                    self.program.children.append(self.function())
                else:
                    self.program.children.append(self.statement())
            except AnalysisError as error:
                self.errors.append(error)
                self.synchronize(start, in_block=False)
        if self.errors:
            self.errors[0].errors = self.errors
            raise self.errors[0]
        return self.program

    def synchronize(self, start: int, *, in_block: bool) -> None:
        # Track braces already consumed so a discarded body stays in its scope.
        depth = 0
        parentheses = 0
        for_header = self.tokens[start].text == "for"
        for token in self.tokens[start:self.pos]:
            if token.text == "{":
                depth += 1
            elif token.text == "}":
                depth = max(0, depth - 1)
            elif token.text == "(":
                parentheses += 1
            elif token.text == ")":
                parentheses = max(0, parentheses - 1)
        starters = {"let", "const", "fn", "print", "assert", "if", "while", "for", "break", "continue", "return", "++", "--"}
        while self.token.kind != "EOF":
            text = self.token.text
            if depth == 0:
                if text == "}":
                    if not in_block:
                        self.pos += 1
                    return
                # A for header contains semicolons that do not end statements.
                inside_header = for_header and parentheses > 0
                if text == ";" and not inside_header:
                    self.pos += 1
                    return
                assignment = self.token.kind == "IDENT" and self.tokens[self.pos + 1].text in {
                    "=", "+=", "-=", "*=", "/=", "++", "--",
                }
                # Preserve the next statement, but never retry the failed start.
                if self.pos > start and not inside_header and (text in starters or assignment):
                    return
            if text == "{":
                depth += 1
            elif text == "}":
                depth -= 1
                self.pos += 1
                if depth == 0:
                    return
                continue
            elif text == "(":
                parentheses += 1
            elif text == ")":
                parentheses = max(0, parentheses - 1)
            self.pos += 1

    def annotation(self) -> dict[str, object]:
        token = self.token
        if token.text in PRIMITIVES or token.text in DIMENSIONS:
            self.pos += 1
            return {"kind": "primitive" if token.text in PRIMITIVES else "dimension", "name": token.text, "line": token.line}
        if self.match("["):
            opening = self.tokens[self.pos - 1]
            spec = self.unit_expression(opening.line)
            closing = self.take("]")
            content = self.source[opening.end:closing.start]
            if len(content) > 128 or not content.isascii():
                self.fail("unit annotation contents must be at most 128 ASCII characters", opening)
            return {"kind": "unit", "unit": spec, "line": opening.line}
        self.fail(f"expected a primitive, named-dimension, or exact-unit annotation; found {token.text!r}", token)
        raise AssertionError

    def declaration(self, semicolon: bool = True) -> Node:
        start = self.token
        mutable = self.match("let") is not None
        if not mutable:
            self.take("const")
        self.productions.append(
            "DeclarationStatement ::= Declaration ';'"
            if semicolon
            else "ForInitialization ::= VariableDeclaration"
        )
        self.productions.append(
            "VariableDeclaration ::= 'let' Identifier [ ':' Annotation ] [ '=' Initializer ]"
            if mutable
            else "ConstantDeclaration ::= 'const' Identifier ':' Annotation '=' Initializer"
        )
        name = self.identifier("binding name")
        annotation = self.annotation() if self.match(":") else None
        initializer = None
        if self.match("="):
            if self.at("input"):
                initializer = self.input_expression()
            else:
                initializer = self.expression()
        elif not mutable:
            self.fail("constant declaration requires an initializer")
        if semicolon:
            self.take(";")
        return Node("declare", start.line, extra={
            "name": name.text, "mutable": mutable, "annotation": annotation, "initializer": initializer,
        })

    def input_expression(self) -> Node:
        start = self.take("input")
        self.take("(")
        self.take(")")
        return Node("input", start.line)

    def function(self) -> Node:
        self.productions.append(
            "FunctionDeclaration ::= 'fn' Identifier '(' Parameters ')' [ ':' Annotation ] Block"
        )
        start = self.take("fn")
        name = self.identifier("function name")
        self.take("(")
        params = []
        if not self.at(")"):
            while True:
                param = self.identifier("parameter name")
                self.take(":")
                annotation = self.annotation()
                params.append((param.text, annotation, param.line))
                if not self.match(","):
                    break
        self.take(")")
        result = None
        if self.match(":"):
            result = self.annotation()
        body = self.block()
        return Node("function", start.line, children=[body], extra={
            "name": name.text, "params": params, "result": result,
        })

    def block(self) -> Node:
        self.productions.append("Block ::= '{' { Statement } '}'")
        opening = self.take("{")
        statements = []
        while not self.at("}") and self.token.kind != "EOF":
            start = self.pos
            try:
                if self.at("fn"):
                    self.fail("function declarations are only allowed at the top level")
                statements.append(self.statement())
            except AnalysisError as error:
                self.errors.append(error)
                self.synchronize(start, in_block=True)
        self.take("}")
        return Node("block", opening.line, children=statements)

    def statement(self) -> Node:
        token = self.token
        if self.at("let") or self.at("const"):
            return self.declaration()
        if self.at("print"):
            self.productions.append("Statement ::= 'print' '(' Expression { ',' Expression } ')' ';'")
            start = self.take("print")
            self.take("(")
            args = [self.expression()]
            while self.match(","):
                args.append(self.expression())
            self.take(")")
            self.take(";")
            return Node("print", start.line, children=args)
        if self.at("assert"):
            self.productions.append("Statement ::= 'assert' Expression ';'")
            start = self.take("assert")
            expr = self.expression()
            self.take(";")
            return Node("assert", start.line, children=[expr])
        if self.at("if"):
            return self.if_statement()
        if self.at("while"):
            return self.while_statement()
        if self.at("for"):
            return self.for_statement()
        if self.at("break") or self.at("continue"):
            self.productions.append("Statement ::= ('break' | 'continue') ';'")
            start = self.token
            self.pos += 1
            self.take(";")
            return Node(start.text, start.line)
        if self.at("return"):
            self.productions.append("Statement ::= 'return' [ Expression ] ';'")
            start = self.take("return")
            expr = None if self.at(";") else self.expression()
            self.take(";")
            return Node("return", start.line, children=[] if expr is None else [expr])
        if self.at("++") or self.at("--"):
            expr = self.prefix_update()
            self.take(";")
            return Node("update_statement", token.line, children=[expr])
        if token.kind == "IDENT":
            # SML deliberately has no general expression-statement production.
            if self.tokens[self.pos + 1].text in ("=", "+=", "-=", "*=", "/="):
                return self.assignment_statement()
            if self.tokens[self.pos + 1].text in ("++", "--"):
                expr = self.postfix_update()
                self.take(";")
                return Node("update_statement", token.line, children=[expr])
        self.fail(f"expected a statement, found {token.text!r}", token)
        raise AssertionError

    def assignment(self, semicolon: bool) -> Node:
        self.productions.append("AssignmentStatement ::= Identifier AssignmentOperator Expression ';'")
        name = self.identifier("assignment target")
        op = self.token
        if op.text not in ("=", "+=", "-=", "*=", "/="):
            self.fail("expected an assignment operator")
        self.pos += 1
        if op.text == "=" and self.at("input"):
            rhs = self.input_expression()
        else:
            rhs = self.expression()
        if semicolon:
            self.take(";")
        return Node("assignment", name.line, value=op.text, children=[rhs], extra={"name": name.text})

    def assignment_statement(self) -> Node:
        return self.assignment(True)

    def if_statement(self) -> Node:
        self.productions.append("IfStatement ::= 'if' '(' Expression ')' [ 'then' ] Block [ 'else' ( IfStatement | Block ) ]")
        start = self.take("if")
        self.take("(")
        condition = self.expression()
        self.take(")")
        self.match("then")
        body = self.block()
        branches = [Node("branch", start.line, children=[condition, body])]
        if self.match("else"):
            if self.at("if"):
                branches.extend(self.if_statement().children)
            else:
                branches.append(Node("else_branch", self.token.line, children=[self.block()]))
        return Node("if", start.line, children=branches)

    def while_statement(self) -> Node:
        self.productions.append("WhileStatement ::= 'while' '(' Expression ')' [ 'do' ] Block")
        start = self.take("while")
        self.take("(")
        condition = self.expression()
        self.take(")")
        self.match("do")
        return Node("while", start.line, children=[condition, self.block()])

    def for_statement(self) -> Node:
        self.productions.append("ForStatement ::= 'for' '(' ForInitialization ';' Expression ';' Update ')' [ 'do' ] Block")
        start = self.take("for")
        self.take("(")
        if not self.at("let") and not self.at("const"):
            self.fail("for initialization must be a variable declaration")
        init = self.declaration(semicolon=False)
        self.take(";")
        condition = self.expression()
        self.take(";")
        if self.at("++") or self.at("--"):
            update = self.prefix_update()
        elif self.token.kind == "IDENT" and self.tokens[self.pos + 1].text in ("++", "--"):
            update = self.postfix_update()
        else:
            update = self.assignment(semicolon=False)
        self.take(")")
        self.match("do")
        body = self.block()
        return Node("for", start.line, children=[init, condition, update, body])

    def prefix_update(self) -> Node:
        op = self.token
        self.pos += 1
        operand = self.update_operand()
        return Node("prefix_update", op.line, value=op.text, children=[operand])

    def postfix_update(self) -> Node:
        operand = self.update_operand()
        op = self.token
        if op.text not in ("++", "--"):
            self.fail("expected ++ or -- after update operand")
        self.pos += 1
        return Node("postfix_update", op.line, value=op.text, children=[operand])

    def update_operand(self) -> Node:
        if self.token.kind == "IDENT":
            token = self.token
            self.pos += 1
            return Node("identifier", token.line, value=token.text)
        if self.token.kind == "NUMBER":
            token = self.token
            self.pos += 1
            self.validate_number(token)
            return Node("number", token.line, value=token.text)
        self.fail("update operand must be an identifier or numeric literal")
        raise AssertionError

    def expression(self) -> Node:
        self.productions.append("Expression ::= LogicalOr")
        return self.logical_or()

    def logical_or(self) -> Node:
        left = self.logical_and()
        while self.match("||"):
            op = self.tokens[self.pos - 1]
            left = Node("binary", op.line, value=op.text, children=[left, self.logical_and()])
        return left

    def logical_and(self) -> Node:
        left = self.equality()
        while self.match("&&"):
            op = self.tokens[self.pos - 1]
            left = Node("binary", op.line, value=op.text, children=[left, self.equality()])
        return left

    def equality(self) -> Node:
        left = self.relational()
        if self.token.text in ("==", "!="):
            op = self.token
            self.pos += 1
            left = Node("binary", op.line, value=op.text, children=[left, self.relational()])
            if self.token.text in ("==", "!="):
                self.fail("equality comparisons cannot be chained")
        return left

    def relational(self) -> Node:
        left = self.additive()
        if self.token.text in ("<", "<=", ">", ">="):
            op = self.token
            self.pos += 1
            left = Node("binary", op.line, value=op.text, children=[left, self.additive()])
            if self.token.text in ("<", "<=", ">", ">="):
                self.fail("relational comparisons cannot be chained")
        return left

    def additive(self) -> Node:
        left = self.multiplicative()
        while self.token.text in ("+", "-"):
            op = self.token
            self.pos += 1
            left = Node("binary", op.line, value=op.text, children=[left, self.multiplicative()])
        return left

    def multiplicative(self) -> Node:
        left = self.unary()
        while self.token.text in ("*", "/", "%"):
            op = self.token
            self.pos += 1
            left = Node("binary", op.line, value=op.text, children=[left, self.unary()])
        return left

    def unary(self) -> Node:
        if self.token.text in ("!", "+", "-"):
            op = self.token
            self.pos += 1
            return Node("unary", op.line, value=op.text, children=[self.unary()])
        if self.token.text in ("++", "--"):
            return self.prefix_update()
        return self.power()

    def power(self) -> Node:
        left = self.postfix()
        if self.match("^"):
            op = self.tokens[self.pos - 1]
            return Node("binary", op.line, value="^", children=[left, self.unary()])
        return left

    def postfix(self) -> Node:
        token = self.token
        if token.kind == "IDENT":
            self.pos += 1
            if token.text == "input" and self.at("("):
                self.fail("input() is only allowed as a whole initializer or '=' assignment right-hand side", token)
            if self.match("("):
                args = []
                if not self.at(")"):
                    args.append(self.expression())
                    while self.match(","):
                        args.append(self.expression())
                self.take(")")
                result = Node("call", token.line, value=token.text, children=args)
            else:
                result = Node("identifier", token.line, value=token.text)
        elif token.kind == "NUMBER":
            self.pos += 1
            self.validate_number(token)
            if self.pos < len(self.tokens) and self.token.start == token.end and self.token.kind == "IDENT":
                unit = self.token
                self.pos += 1
                spec = UnitSyntax([(unit.text, 1, unit.line)], unit.line)
                result = Node("quantity", token.line, value=token.text, extra={"unit": spec})
            elif self.pos < len(self.tokens) and self.token.start == token.end and self.at("["):
                opening = self.token
                self.pos += 1
                spec = self.unit_expression(opening.line)
                self.take("]")
                result = Node("quantity", token.line, value=token.text, extra={"unit": spec})
            else:
                result = Node("number", token.line, value=token.text)
        elif token.kind == "STRING":
            self.pos += 1
            result = Node("string", token.line, value=token.text[1:-1])
        elif token.text in ("true", "false"):
            self.pos += 1
            result = Node("boolean", token.line, value=token.text == "true")
        elif self.match("("):
            result = Node("group", token.line, children=[self.expression()])
            self.take(")")
        else:
            self.fail(f"expected an expression, found {token.text!r}", token)

        if result.kind in ("identifier", "number"):
            if self.token.text in ("++", "--"):
                op = self.token
                self.pos += 1
                result = Node("postfix_update", op.line, value=op.text, children=[result])
        while self.match("as"):
            start = self.tokens[self.pos - 1]
            self.match("to")
            target = self.unit_target()
            result = Node("convert", start.line, children=[result], extra={"target": target})
        return result

    def unit_target(self) -> UnitSyntax:
        if self.match("["):
            opening = self.tokens[self.pos - 1]
            spec = self.unit_expression(opening.line)
            self.take("]")
            return spec
        unit = self.identifier("unit symbol")
        return UnitSyntax([(unit.text, 1, unit.line)], unit.line)

    def unit_expression(self, line: int) -> UnitSyntax:
        factors = self.unit_product()
        if self.match("/"):
            if self.match("("):
                denominator = self.unit_product()
                self.take(")")
            else:
                denominator = [self.unit_power()]
            factors.extend((name, -power, factor_line) for name, power, factor_line in denominator)
        if len(factors) > 8:
            self.fail("a unit expression may contain at most eight unit factors", self.tokens[self.pos - 1])
        return UnitSyntax(factors, line)

    def unit_product(self) -> list[tuple[str, int, int]]:
        factors = [self.unit_power()]
        while self.match("*"):
            factors.append(self.unit_power())
        return factors

    def unit_power(self) -> tuple[str, int, int]:
        symbol = self.identifier("unit symbol")
        exponent = 1
        if self.match("^"):
            negative = self.match("-") is not None
            token = self.token
            if token.kind != "NUMBER" or not DIGITS_RE.fullmatch(token.text):
                self.fail("unit exponent must be a signed integer")
            self.pos += 1
            digits = token.text.lstrip("0") or "0"
            if len(digits) > 2:
                self.fail("written unit exponent must be between -16 and 16", token)
            exponent = int(digits) * (-1 if negative else 1)
            if exponent < -16 or exponent > 16:
                self.fail("written unit exponent must be between -16 and 16", token)
        return symbol.text, exponent, symbol.line

    def validate_number(self, token: Token) -> None:
        if not NUMBER_RE.fullmatch(token.text):
            self.fail(f"invalid numeric literal {token.text!r}; leading zeros and incomplete decimals are not allowed", token)


@dataclass(frozen=True)
class UnitRep:
    dims: tuple[int, int, int]
    scale: Optional[Fraction]


@dataclass(frozen=True)
class TypeInfo:
    kind: str
    dims: tuple[int, int, int] = (0, 0, 0)
    scale: Optional[Fraction] = Fraction(1)

    @property
    def numeric(self) -> bool:
        return self.kind in ("int", "float")

@dataclass
class Constraint:
    kind: str
    name: str
    dims: Optional[tuple[int, int, int]] = None
    unit: Optional[UnitRep] = None


@dataclass
class Binding:
    name: str
    mutable: bool
    line: int
    constraint: Optional[Constraint]
    info: Optional[TypeInfo]
    initialized: bool
    invalid: bool = False


@dataclass
class FunctionInfo:
    name: str
    line: int
    params: list[tuple[str, Constraint, int]]
    result: Optional[Constraint]


class Scope:
    def __init__(self, parent: Optional["Scope"] = None):
        self.parent = parent
        self.values: dict[str, Binding] = {}

    def lookup(self, name: str) -> Optional[Binding]:
        scope: Optional[Scope] = self
        while scope is not None:
            if name in scope.values:
                return scope.values[name]
            scope = scope.parent
        return None


DIMENSION_VECTORS = {
    "Length": (1, 0, 0),
    "Mass": (0, 1, 0),
    "Time": (0, 0, 1),
    "Force": (1, 1, -2),
}


def built_in_units() -> dict[str, UnitRep]:
    one = Fraction(1)
    return {
        "m": UnitRep((1, 0, 0), one),
        "cm": UnitRep((1, 0, 0), Fraction(1, 100)),
        "mm": UnitRep((1, 0, 0), Fraction(1, 1000)),
        "km": UnitRep((1, 0, 0), Fraction(1000)),
        "mi": UnitRep((1, 0, 0), Fraction(1609344, 1000)),
        "ft": UnitRep((1, 0, 0), Fraction(3048, 10000)),
        "in": UnitRep((1, 0, 0), Fraction(254, 10000)),
        "kg": UnitRep((0, 1, 0), one),
        "s": UnitRep((0, 0, 1), one),
        "min": UnitRep((0, 0, 1), Fraction(60)),
        "N": UnitRep((1, 1, -2), one),
        "kN": UnitRep((1, 1, -2), Fraction(1000)),
    }


class SemanticAnalyzer:
    def __init__(self, program: Node):
        self.program = program
        self.units = built_in_units()
        self.functions: dict[str, FunctionInfo] = {}
        self.global_scope = Scope()
        self.function_nodes: list[Node] = []
        self.return_constraint: Optional[Constraint] = None
        self.loop_depth = 0
        self.in_function = False
        self.errors: list[AnalysisError] = []
        self.invalid_functions: set[str] = set()

    def fail(self, node: Node, message: str) -> None:
        raise AnalysisError("Semantic", node.line, message)

    def constraint(self, annotation: Optional[dict[str, object]], node: Node) -> Optional[Constraint]:
        if annotation is None:
            return None
        kind = str(annotation["kind"])
        name = str(annotation["name"]) if "name" in annotation else ""
        if kind == "primitive":
            return Constraint("primitive", name)
        if kind == "dimension":
            return Constraint("dimension", name, dims=DIMENSION_VECTORS[name])
        rep = self.resolve_unit(annotation["unit"])  # type: ignore[arg-type]
        return Constraint("unit", "unit", dims=rep.dims, unit=rep)

    def resolve_unit(self, syntax: UnitSyntax) -> UnitRep:
        dims = [0, 0, 0]
        scale = Fraction(1)
        for name, exponent, line in syntax.factors:
            unit = self.units.get(name)
            if unit is None:
                raise AnalysisError("Semantic", line, f"unknown unit symbol {name!r}")
            for index in range(3):
                dims[index] += unit.dims[index] * exponent
            if unit.scale is None:
                scale = None  # type: ignore[assignment]
            elif scale is not None:
                try:
                    scale *= unit.scale ** exponent
                except (OverflowError, ZeroDivisionError):
                    raise AnalysisError("Semantic", line, "unit scale cannot be represented")
        if any(value < -32 or value > 32 for value in dims):
            raise AnalysisError("Semantic", syntax.line, "normalized unit dimension exponent must be between -32 and 32")
        return UnitRep(tuple(dims), scale)

    def analyze(self) -> dict[str, object]:
        self._collect_functions()
        for node in self.program.children:
            if node.kind != "function":
                self.check_statement(node, self.global_scope)
        for node in self.function_nodes:
            self._function(node)
        if self.errors:
            self.errors.sort(key=lambda error: (error.line, error.column))
            self.errors[0].errors = self.errors
            raise self.errors[0]
        return self.output()

    def output(self) -> dict[str, object]:
        symbols = [
            {
                "name": binding.name,
                "kind": "variable" if binding.mutable else "constant",
                "type": self.describe(binding.info) if binding.info else self.describe_constraint(binding.constraint),
                "initialized": binding.initialized,
                "invalid": binding.invalid,
                "line": binding.line,
            }
            for binding in self.global_scope.values.values()
        ]
        functions = [
            {
                "name": function.name,
                "kind": "function",
                "parameters": [
                    {"name": name, "type": self.describe_constraint(constraint)}
                    for name, constraint, _line in function.params
                ],
                "returnType": self.describe_constraint(function.result),
                "line": function.line,
            }
            for function in self.functions.values()
        ]
        return {"symbols": symbols, "functions": functions}

    def describe_constraint(self, constraint: Optional[Constraint]) -> str:
        if constraint is None:
            return "inferred"
        if constraint.kind == "unit" and constraint.unit is not None:
            return f"unit quantity (dimension {constraint.unit.dims}, scale {constraint.unit.scale})"
        if constraint.kind == "dimension" and constraint.dims is not None:
            return f"{constraint.name} quantity (dimension {constraint.dims})"
        return constraint.name

    def _collect_functions(self) -> None:
        for node in self.program.children:
            if node.kind != "function":
                continue
            try:
                self._collect_function(node)
            except AnalysisError as error:
                self.errors.append(error)
                self.invalid_functions.add(str(node.extra["name"]))

    def _collect_function(self, node: Node) -> None:
        name = str(node.extra["name"])
        if name in self.functions or name in self.global_scope.values:
            self.fail(node, f"duplicate top-level declaration {name!r}")
        if name in self.units:
            self.fail(node, f"registered unit symbol {name!r} cannot be declared as a function")
        params = []
        seen = set()
        for param_name, annotation, line in node.extra["params"]:  # type: ignore[union-attr]
            if param_name in seen:
                raise AnalysisError("Semantic", line, f"duplicate parameter {param_name!r}")
            if param_name in self.units:
                raise AnalysisError("Semantic", line, f"registered unit symbol {param_name!r} cannot be declared as a value")
            seen.add(param_name)
            param_node = Node("annotation", line)
            params.append((param_name, self.constraint(annotation, param_node), line))
        result = self.constraint(node.extra["result"], node)  # type: ignore[arg-type]
        self.functions[name] = FunctionInfo(name, node.line, params, result)
        self.function_nodes.append(node)

    def _function(self, node: Node) -> None:
        signature = self.functions[str(node.extra["name"])]
        scope = Scope(self.global_scope)
        for name, constraint, line in signature.params:
            info = self._info_from_constraint(constraint)
            scope.values[name] = Binding(name, True, line, constraint, info, True)
        old_return = self.return_constraint
        old_loop = self.loop_depth
        old_in_function = self.in_function
        self.return_constraint = signature.result
        self.loop_depth = 0
        self.in_function = True
        globals_before = self._snapshot(self.global_scope)
        try:
            self.block(node.children[0], scope, new_scope=False)
        finally:
            self._restore(globals_before)
            self.return_constraint = old_return
            self.loop_depth = old_loop
            self.in_function = old_in_function

    def _info_from_constraint(self, constraint: Optional[Constraint]) -> Optional[TypeInfo]:
        if constraint is None:
            return None
        if constraint.kind == "primitive":
            kind = constraint.name
            return TypeInfo(kind) if kind in ("int", "float") else TypeInfo(kind)
        if constraint.kind == "dimension":
            return TypeInfo("float", constraint.dims or (0, 0, 0), None)
        assert constraint.unit is not None
        return TypeInfo("float", constraint.unit.dims, constraint.unit.scale)

    def _matches(self, info: TypeInfo, constraint: Constraint) -> bool:
        if constraint.kind == "primitive":
            if constraint.name == "float":
                return info.numeric and not any(info.dims) and info.scale == Fraction(1)
            return info.kind == constraint.name and not (info.numeric and any(info.dims)) and info.scale == Fraction(1)
        if constraint.kind == "dimension":
            return info.numeric and info.dims == constraint.dims
        assert constraint.unit is not None
        if not info.numeric or info.dims != constraint.unit.dims:
            return False
        return info.scale == constraint.unit.scale

    def _compatible_assignment(self, source: TypeInfo, target: TypeInfo, node: Node) -> None:
        if (
            target.kind == "float"
            and source.kind == "int"
            and source.dims == target.dims
            and source.scale == target.scale
        ):
            return
        if source.kind != target.kind:
            self.fail(node, f"type mismatch: cannot assign {self.describe(source)} to {self.describe(target)}")
        if source.dims != target.dims:
            self.fail(node, f"dimension mismatch: cannot assign {self.describe(source)} to {self.describe(target)}")
        if source.scale != target.scale:
            self.fail(node, f"unit representation mismatch: cannot assign {self.describe(source)} to {self.describe(target)} without an explicit conversion")

    def _declare(self, node: Node, scope: Scope) -> None:
        name = str(node.extra["name"])
        if name in self.units:
            self.fail(node, f"registered unit symbol {name!r} cannot be declared as a value")
        if name in scope.values:
            self.fail(node, f"redeclaration of {name!r} in the same scope")
        if scope is self.global_scope and name in self.functions:
            self.fail(node, f"name {name!r} is already declared as a function")
        mutable = bool(node.extra["mutable"])
        initializer = node.extra["initializer"]
        binding = Binding(name, mutable, node.line, None, None, False)
        scope.values[name] = binding
        constraint = self.constraint(node.extra["annotation"], node)  # type: ignore[arg-type]
        binding.constraint = constraint
        if initializer is None:
            if constraint is not None:
                if constraint.kind == "primitive":
                    binding.info = self._info_from_constraint(constraint)
                elif constraint.kind == "unit":
                    binding.info = self._info_from_constraint(constraint)
            return
        if isinstance(initializer, Node) and initializer.kind == "input":
            binding.info = self._input_target(constraint, None, node)
        else:
            info = self.expression(initializer, scope)
            self._check_constraint(info, constraint, node, "initializer")
            if constraint and constraint.kind == "primitive" and constraint.name == "float" and info.kind == "int":
                info = TypeInfo("float")
            binding.info = info
        binding.initialized = True

    def _input_target(self, constraint: Optional[Constraint], binding: Optional[Binding], node: Node) -> TypeInfo:
        if binding is not None:
            if not binding.initialized and binding.constraint and binding.constraint.kind in ("primitive", "unit"):
                info = self._info_from_constraint(binding.constraint)
                if info is not None:
                    return info
            if binding.initialized and binding.info is not None:
                return binding.info
        if constraint is not None and constraint.kind in ("primitive", "unit"):
            info = self._info_from_constraint(constraint)
            if info is not None:
                return info
        self.fail(node, "input() requires a known primitive type or exact unit on its target")
        raise AssertionError

    def _check_constraint(self, info: TypeInfo, constraint: Optional[Constraint], node: Node, context: str) -> None:
        if constraint is None:
            return
        if constraint.kind == "primitive" and constraint.name == "float" and info.kind == "int" and not any(info.dims) and info.scale == Fraction(1):
            return
        if not self._matches(info, constraint):
            if constraint.kind == "dimension":
                reason = f"expected dimension {constraint.name}, found {self.describe(info)}"
            elif constraint.kind == "unit":
                reason = f"expected exact unit annotation, found {self.describe(info)}"
            else:
                reason = f"expected {constraint.name}, found {self.describe(info)}"
            self.fail(node, f"{context} type mismatch: {reason}")

    def _lookup(self, name: str, node: Node, scope: Scope) -> Binding:
        binding = scope.lookup(name)
        if binding is None:
            if name in self.functions:
                self.fail(node, f"function {name!r} cannot be used as a value")
            self.fail(node, f"undeclared variable {name!r}")
        if binding.invalid:
            raise _DependentError
        if not binding.initialized or binding.info is None:
            self.fail(node, f"variable {name!r} is used before it has a value")
        return binding

    def expression(self, node: Node, scope: Scope) -> TypeInfo:
        kind = node.kind
        if kind == "number":
            return TypeInfo("float" if "." in str(node.value) else "int")
        if kind == "quantity":
            rep = self.resolve_unit(node.extra["unit"])  # type: ignore[arg-type]
            return TypeInfo("float" if "." in str(node.value) else "int", rep.dims, rep.scale)
        if kind == "string":
            return TypeInfo("text")
        if kind == "boolean":
            return TypeInfo("bool")
        if kind == "group":
            return self.expression(node.children[0], scope)
        if kind == "identifier":
            binding = self._lookup(str(node.value), node, scope)
            assert binding.info is not None
            return binding.info
        if kind in ("prefix_update", "postfix_update"):
            return self._update_value(node, scope)
        if kind == "call":
            return self._call(node, scope)
        if kind == "convert":
            source = self.expression(node.children[0], scope)
            target = self.resolve_unit(node.extra["target"])  # type: ignore[arg-type]
            if not source.numeric or source.dims != target.dims:
                self.fail(node, f"conversion target has incompatible dimension; source is {self.describe(source)}")
            return TypeInfo(source.kind, target.dims, target.scale)
        if kind == "unary":
            value = self.expression(node.children[0], scope)
            op = str(node.value)
            if op == "!":
                if value.kind != "bool":
                    self.fail(node, f"operator ! requires bool, found {self.describe(value)}")
                return TypeInfo("bool")
            if not value.numeric:
                self.fail(node, f"unary {op} requires a numeric operand, found {self.describe(value)}")
            return value
        if kind == "binary":
            return self._binary(node, scope)
        self.fail(node, f"internal analyzer error: unsupported expression {kind}")
        raise AssertionError

    def _call(self, node: Node, scope: Scope) -> TypeInfo:
        name = str(node.value)
        function = self.functions.get(name)
        if function is None:
            if name in self.invalid_functions:
                raise _DependentError
            self.fail(node, f"undeclared function {name!r}")
        if len(node.children) != len(function.params):
            self.fail(node, f"function {name!r} expects {len(function.params)} argument(s), got {len(node.children)}")
        for arg, (param_name, constraint, _) in zip(node.children, function.params):
            info = self.expression(arg, scope)
            if constraint.kind == "primitive" and constraint.name == "float" and info.kind == "int" and not any(info.dims) and info.scale == Fraction(1):
                continue
            if not self._matches(info, constraint):
                self.fail(arg, f"argument for {param_name!r} does not match its {constraint.name} annotation")
        if function.result is None:
            self.fail(node, f"void function {name!r} cannot be used as an expression")
        if function.result.kind == "primitive":
            info = self._info_from_constraint(function.result)
            assert info is not None
            return info
        if function.result.kind == "unit":
            info = self._info_from_constraint(function.result)
            assert info is not None
            return info
        assert function.result.dims is not None
        return TypeInfo("float", function.result.dims, None)

    def _binary(self, node: Node, scope: Scope) -> TypeInfo:
        left = self.expression(node.children[0], scope)
        right = self.expression(node.children[1], scope)
        op = str(node.value)
        if op in ("&&", "||"):
            if left.kind != "bool" or right.kind != "bool":
                self.fail(node, f"operator {op} requires bool operands")
            return TypeInfo("bool")
        if op in ("==", "!="):
            if left.numeric and right.numeric:
                self._same_numeric_representation(left, right, node, op)
            elif left.kind != right.kind:
                self.fail(node, f"operator {op} requires operands of the same type")
            return TypeInfo("bool")
        if op in ("<", "<=", ">", ">="):
            if not left.numeric or not right.numeric:
                self.fail(node, f"operator {op} requires numeric operands")
            self._same_numeric_representation(left, right, node, op)
            return TypeInfo("bool")
        if op in ("+", "-", "%"):
            if not left.numeric or not right.numeric:
                self.fail(node, f"operator {op} requires numeric operands")
            self._same_numeric_representation(left, right, node, op)
            return TypeInfo("float" if "float" in (left.kind, right.kind) or op == "/" else "int", left.dims, left.scale)
        if op in ("*", "/"):
            if not left.numeric or not right.numeric:
                self.fail(node, f"operator {op} requires numeric operands")
            dims = tuple(a + b if op == "*" else a - b for a, b in zip(left.dims, right.dims))
            scale = self._combine_scale(left.scale, right.scale, op, node)
            if any(d < -32 or d > 32 for d in dims):
                self.fail(node, "normalized unit dimension exponent must be between -32 and 32")
            if not any(dims) and scale != Fraction(1):
                self.fail(node, "dimensionless result has a residual unit scale; convert operands explicitly")
            return TypeInfo("float" if "float" in (left.kind, right.kind) or op == "/" else "int", dims, scale)
        if op == "^":
            if not left.numeric or not right.numeric or any(right.dims) or right.scale != Fraction(1):
                self.fail(node, "operator ^ requires a numeric base and a dimensionless numeric exponent")
            exponent_node = node.children[1]
            exponent = self._constant_integer(exponent_node)
            if any(left.dims) and exponent is None:
                self.fail(node, "a dimensioned base requires a compile-time integer exponent")
            if exponent is None:
                return TypeInfo("float")
            dims = tuple(value * exponent for value in left.dims)
            if any(d < -32 or d > 32 for d in dims):
                self.fail(node, "normalized unit dimension exponent must be between -32 and 32")
            if not any(dims) and left.scale not in (None, Fraction(1)) and exponent != 0:
                self.fail(node, "dimensionless result has a residual unit scale; convert operands explicitly")
            try:
                scale = Fraction(1) if exponent == 0 else (
                    left.scale ** exponent if left.scale is not None else None
                )
            except (OverflowError, ZeroDivisionError):
                self.fail(node, "unit scale calculation failed")
            if not any(dims) and scale != Fraction(1):
                self.fail(node, "dimensionless result has a residual unit scale; convert operands explicitly")
            return TypeInfo("float", dims, scale)
        self.fail(node, f"unsupported operator {op!r}")
        raise AssertionError

    def _constant_integer(self, node: Node) -> Optional[int]:
        if node.kind == "group":
            return self._constant_integer(node.children[0])
        if node.kind == "number" and "." not in str(node.value):
            digits = str(node.value).lstrip("0") or "0"
            return int(digits) if len(digits) <= 1000 else 10 ** 1000
        if node.kind == "unary" and node.value in ("+", "-"):
            value = self._constant_integer(node.children[0])
            return value if node.value == "+" or value is None else -value
        return None

    def _combine_scale(self, left: Optional[Fraction], right: Optional[Fraction], op: str, node: Node) -> Optional[Fraction]:
        if left is None or right is None:
            return None
        try:
            return left * right if op == "*" else left / right
        except ZeroDivisionError:
            self.fail(node, "unit scale calculation failed")
        raise AssertionError

    def _same_numeric_representation(self, left: TypeInfo, right: TypeInfo, node: Node, op: str) -> None:
        if left.dims != right.dims:
            self.fail(node, f"operator {op} requires matching dimensions, found {self.describe(left)} and {self.describe(right)}")
        if left.scale is None or right.scale is None:
            self.fail(node, f"operator {op} cannot prove an exact unit representation; use an explicit conversion")
        if left.scale != right.scale:
            self.fail(node, f"operator {op} requires the same exact unit representation; use an explicit conversion")

    def _update_value(self, node: Node, scope: Scope) -> TypeInfo:
        operand = node.children[0]
        if operand.kind == "number":
            return TypeInfo("int" if "." not in str(operand.value) else "float")
        binding = self._lookup(str(operand.value), operand, scope)
        assert binding.info is not None
        if not binding.mutable:
            self.fail(node, f"cannot update constant {binding.name!r}")
        if not binding.info.numeric or any(binding.info.dims) or binding.info.scale != Fraction(1):
            self.fail(node, "++ and -- require a dimensionless numeric operand")
        return binding.info

    def check_statement(self, node: Node, scope: Scope) -> None:
        name = str(node.extra["name"]) if node.kind == "declare" else None
        previous = scope.values.get(name) if name is not None else None
        try:
            self.statement(node, scope)
        except (AnalysisError, _DependentError) as error:
            if isinstance(error, AnalysisError):
                self.errors.append(error)
            if name is not None:
                binding = scope.values.get(name)
                if binding is not None and binding is not previous:
                    binding.invalid = True

    def check_condition(self, node: Node, scope: Scope, context: str) -> None:
        try:
            info = self.expression(node, scope)
            if info.kind != "bool":
                self.fail(node, f"{context} condition must be bool, found {self.describe(info)}")
        except AnalysisError as error:
            self.errors.append(error)
        except _DependentError:
            pass

    def statement(self, node: Node, scope: Scope) -> None:
        kind = node.kind
        if kind == "declare":
            self._declare(node, scope)
            return
        if kind == "assignment":
            self._assignment(node, scope)
            return
        if kind in ("update_statement", "prefix_update", "postfix_update"):
            self.expression(node.children[0] if kind == "update_statement" else node, scope)
            return
        if kind == "print":
            for child in node.children:
                self.expression(child, scope)
            return
        if kind == "assert":
            info = self.expression(node.children[0], scope)
            if info.kind != "bool":
                self.fail(node, f"assert requires bool, found {self.describe(info)}")
            return
        if kind == "block":
            self.block(node, scope)
            return
        if kind == "if":
            base = self._snapshot(scope)
            paths = []
            has_else = False
            for branch in node.children:
                self._restore(base)
                if branch.kind == "branch":
                    self.check_condition(branch.children[0], scope, "if")
                    self.block(branch.children[1], scope)
                else:
                    has_else = True
                    self.block(branch.children[0], scope)
                paths.append(self._snapshot(scope))
            if not has_else:
                paths.append(base)
            self._restore(base)
            self._merge_paths(paths, base, node)
            return
        if kind == "while":
            self.check_condition(node.children[0], scope, "while")
            before_body = self._snapshot(scope)
            self.loop_depth += 1
            try:
                self.block(node.children[1], scope)
            finally:
                self.loop_depth -= 1
                self._restore(before_body)
            return
        if kind == "for":
            loop_scope = Scope(scope)
            self.check_statement(node.children[0], loop_scope)
            self.check_condition(node.children[1], loop_scope, "for")
            before_body = self._snapshot(loop_scope)
            self.loop_depth += 1
            try:
                self.block(node.children[3], loop_scope)
                self.check_statement(node.children[2], loop_scope)
            finally:
                self.loop_depth -= 1
                self._restore(before_body)
            return
        if kind in ("break", "continue"):
            if self.loop_depth == 0:
                self.fail(node, f"{kind} is only valid inside a loop")
            return
        if kind == "return":
            if not self.in_function:
                self.fail(node, "return is only valid inside a function")
            if self.return_constraint is None:
                if node.children:
                    self.fail(node, "void function cannot return a value")
                return
            if not node.children:
                self.fail(node, "function with a return annotation must return a value")
            info = self.expression(node.children[0], scope)
            self._check_constraint(info, self.return_constraint, node, "return")
            return
        self.fail(node, f"internal analyzer error: unsupported statement {kind}")

    def block(self, node: Node, parent: Scope, new_scope: bool = True) -> None:
        scope = Scope(parent) if new_scope else parent
        for statement in node.children:
            self.check_statement(statement, scope)

    def _snapshot(self, scope: Scope) -> list[tuple[Binding, Optional[TypeInfo], bool, bool]]:
        snapshot = []
        current: Optional[Scope] = scope
        while current is not None:
            snapshot.extend((binding, binding.info, binding.initialized, binding.invalid) for binding in current.values.values())
            current = current.parent
        return snapshot

    def _restore(self, snapshot: list[tuple[Binding, Optional[TypeInfo], bool, bool]]) -> None:
        for binding, info, initialized, invalid in snapshot:
            binding.info = info
            binding.initialized = initialized
            binding.invalid = invalid

    def _merge_paths(
        self,
        paths: list[list[tuple[Binding, Optional[TypeInfo], bool, bool]]],
        baseline: list[tuple[Binding, Optional[TypeInfo], bool, bool]],
        node: Node,
    ) -> None:
        if not paths:
            return
        for index, (binding, base_info, base_initialized, _base_invalid) in enumerate(baseline):
            states = [path[index][1:] for path in paths]
            if any(invalid for _, _, invalid in states):
                binding.invalid = True
                continue
            binding.invalid = False
            if all(initialized and info is not None for info, initialized, _ in states):
                infos = [info for info, _, _ in states]
                if any(info != infos[0] for info in infos[1:]):
                    self.errors.append(AnalysisError("Semantic", node.line, f"branches assign incompatible types or unit representations to {binding.name!r}"))
                    binding.invalid = True
                    continue
                binding.info = infos[0]
                binding.initialized = True
            else:
                binding.info = base_info
                binding.initialized = base_initialized

    def _assignment(self, node: Node, scope: Scope) -> None:
        name = str(node.extra["name"])
        binding = scope.lookup(name)
        if binding is None:
            self.fail(node, f"undeclared variable {name!r}")
        if not binding.mutable:
            self.fail(node, f"cannot assign to constant {name!r}")
        op = str(node.value)
        if binding.invalid and op != "=":
            raise _DependentError
        rhs = node.children[0]
        if rhs.kind == "input":
            if op != "=":
                self.fail(node, "input() may only be used with the '=' assignment operator")
            binding.info = self._input_target(binding.constraint, binding, node)
            binding.initialized = True
            binding.invalid = False
            return
        source = self.expression(rhs, scope)
        if binding.invalid or not binding.initialized or binding.info is None:
            if op != "=":
                self.fail(node, f"compound assignment requires {name!r} to be initialized")
            self._check_constraint(source, binding.constraint, node, "assignment")
            if binding.constraint and binding.constraint.kind == "primitive" and binding.constraint.name == "float" and source.kind == "int":
                source = TypeInfo("float")
            binding.info = source
            binding.initialized = True
            binding.invalid = False
            return
        if op == "=":
            self._compatible_assignment(source, binding.info, node)
            return
        if binding.info is None:
            self.fail(node, f"variable {name!r} has no inferred type")
        if op in ("+=", "-="):
            if not binding.info.numeric or not source.numeric:
                self.fail(node, f"operator {op} requires numeric operands")
            self._same_numeric_representation(binding.info, source, node, op)
            if binding.info.kind == "int" and source.kind == "float":
                self.fail(node, f"operator {op} would narrow a float result to int")
        elif op in ("*=", "/="):
            if not source.numeric or any(source.dims) or source.scale != Fraction(1):
                self.fail(node, f"operator {op} requires a dimensionless right-hand operand")
            if binding.info.kind == "int" and (source.kind == "float" or op == "/="):
                self.fail(node, f"operator {op} would narrow a float result to int")
        else:
            self.fail(node, f"unsupported assignment operator {op!r}")

    def describe(self, info: TypeInfo) -> str:
        if info.numeric and any(info.dims):
            dims = f"dimension {info.dims}"
            scale = "unknown scale" if info.scale is None else f"scale {info.scale}"
            return f"{info.kind} quantity ({dims}, {scale})"
        return info.kind


@dataclass(frozen=True)
class AnalysisResult:
    grammars: list[str]
    parser_output: dict[str, object]
    semantics_output: dict[str, object]


def _output_value(value: object) -> object:
    if isinstance(value, Node):
        return _node_output(value)
    if isinstance(value, UnitSyntax):
        return {"factors": value.factors, "line": value.line}
    if isinstance(value, Fraction):
        return str(value)
    if isinstance(value, dict):
        return {key: _output_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_output_value(item) for item in value]
    return value


def _node_output(node: Node) -> dict[str, object]:
    result: dict[str, object] = {"kind": node.kind, "line": node.line}
    if node.value is not None:
        result["value"] = _output_value(node.value)
    if node.extra:
        result["details"] = {
            key: value
            for key, value in node.extra.items()
            if value is not None
        }
        result["details"] = _output_value(result["details"])  # type: ignore[arg-type]
    if node.children:
        result["children"] = [_node_output(child) for child in node.children]
    return result


def analyze_source(source: str) -> AnalysisResult:
    tokens = lex(source)
    parser = Parser(tokens, source)
    analyzer: Optional[SemanticAnalyzer] = None
    parser_output: Optional[dict[str, object]] = None
    try:
        program = parser.parse()
        parser_output = {"status": "passed", "tree": _node_output(program)}
        analyzer = SemanticAnalyzer(program)
        semantics_output = {"status": "passed", **analyzer.analyze()}
    except AnalysisError as error:
        error.grammars = parser.productions
        error.parser_output = parser_output or {
            "status": "failed", "tree": _node_output(parser.program)
        }
        error.semantics_output = (
            {"status": "blocked", "reason": "Syntax analysis failed"}
            if error.phase == "Syntax"
            else {
                "status": "failed",
                **(analyzer.output() if analyzer else {"symbols": [], "functions": []}),
                "error": {
                    "message": error.message,
                    "line": error.line,
                    "column": error.column,
                },
                "errors": [
                    {"message": item.message, "line": item.line, "column": item.column}
                    for item in error.errors or [error]
                ],
            }
        )
        raise
    return AnalysisResult(
        grammars=parser.productions,
        parser_output=parser_output,
        semantics_output=semantics_output,
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Parse and statically validate an SML source file.")
    parser.add_argument("file", nargs="?", help="SML file to analyze; reads stdin when omitted")
    args = parser.parse_args(argv)
    try:
        source = Path(args.file).read_text(encoding="utf-8") if args.file else sys.stdin.read()
        analyze_source(source)
    except AnalysisError as error:
        for diagnostic in error.errors or [error]:
            print(diagnostic, file=sys.stderr)
        return 1
    except OSError as error:
        print(f"I/O error: {error}", file=sys.stderr)
        return 2
    print("Syntax analysis successful.")
    print("Semantic analysis successful.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
