"""HTTP API exposing the SML lexer to the local React application."""

from dataclasses import asdict
import re

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

from .lexer import tokenize
from .sml_analyzer import AnalysisError, analyze_source


class AnalyzeRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    source: str = Field(max_length=1_000_000)
    keep_comments: bool = Field(default=False, alias="keepComments")


class ParseRequest(BaseModel):
    source: str = Field(max_length=1_000_000)


app = FastAPI(title="SML Lexical Analyzer API", version="1.0.0")


def explain_error(phase: str, message: str) -> tuple[str, str]:
    if phase == "Lexical":
        return (
            "This character is outside SML's supported ASCII character set.",
            "Remove the highlighted character or replace it with a character supported by SML.",
        )
    if phase == "Syntax":
        if "expected ';'" in message:
            found = re.search(r"found '([^']+)'", message)
            if found and found.group(1) == "<end of input>":
                return (
                    "This statement reaches the end of the file without its required semicolon.",
                    "Add ';' at the end of the statement.",
                )
            return (
                "The previous statement is missing its semicolon before the next token.",
                "Add ';' before the highlighted token.",
            )
        if "expected an expression" in message:
            return (
                "An operator or statement is missing a value here.",
                "Add a valid expression after the highlighted operator.",
            )
        if "unterminated" in message:
            return (
                "A comment or string was opened but not closed.",
                "Add the matching closing delimiter.",
            )
        expected = re.search(r"expected (.+?), found (.+)$", message)
        if expected:
            return (
                f"The parser expected {expected.group(1)} but found {expected.group(2)}.",
                f"Replace the highlighted token with {expected.group(1)}.",
            )
        return (message, "Review the highlighted syntax and correct it.")

    if "requires matching dimensions" in message:
        return (
            "The operation combines physical quantities with different dimensions.",
            "Convert one value so both operands have the same dimension before using this operator.",
        )
    if "undeclared variable" in message or "undeclared function" in message:
        return (
            "This name is used before it has been declared, or its spelling does not match a declaration.",
            "Declare the name first or correct it to match the existing declaration.",
        )
    if "used before it has a value" in message:
        return (
            "This variable may be read before any value has been assigned to it.",
            "Assign a value before this use, including on every control-flow path.",
        )
    if "dimension mismatch" in message or "incompatible dimension" in message:
        return (
            "The value's physical dimension does not match the operation or declaration.",
            "Use a value with the required dimension or convert it explicitly.",
        )
    if "residual unit scale" in message or "explicit conversion" in message:
        return (
            "The calculation leaves a unit scale that cannot be represented implicitly.",
            "Convert an operand explicitly with 'as' before the calculation.",
        )
    if "type mismatch" in message or "requires numeric" in message:
        return (
            "The value's type is not compatible with this operation.",
            "Use a value with the required type or adjust the expression.",
        )
    if "already declared" in message or "redeclaration" in message or "duplicate" in message:
        return (
            "This name has already been declared in a scope where it cannot be declared again.",
            "Rename this declaration or use the existing binding.",
        )
    if "cannot assign to constant" in message or "cannot update constant" in message:
        return (
            "This code attempts to change a constant, which cannot be reassigned.",
            "Use a mutable 'let' binding if the value needs to change.",
        )
    if "only valid inside a loop" in message:
        return (
            "This loop-control statement is outside a loop.",
            "Move it inside a 'while' or 'for' loop.",
        )
    if "return is only valid inside a function" in message:
        return (
            "A return statement appears outside a function.",
            "Move the return into a function body.",
        )
    if "input() requires a known" in message:
        return (
            "The analyzer cannot determine the type of the value read by input().",
            "Add a primitive or exact-unit type annotation to the variable.",
        )
    if "unknown unit symbol" in message:
        return (
            "This unit name is not defined among the language's supported units.",
            "Check the unit spelling or use a supported unit symbol.",
        )
    return (message, "Review the highlighted expression and the reported semantic rule.")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/tokenize")
def analyze(request: AnalyzeRequest) -> dict[str, list[dict]]:
    analyzed = tokenize(request.source, keep_comments=request.keep_comments)
    return {
        "tokens": [
            asdict(token) for token in analyzed
            if token.type not in ("ERR", "EOF")
        ],
        "errors": [asdict(token) for token in analyzed if token.type == "ERR"],
    }


def error_diagnostic(error: AnalysisError, lines: list[str]) -> dict[str, object]:
    column = error.column
    end_column = column + 1
    source_line = lines[error.line - 1] if 1 <= error.line <= len(lines) else ""
    found_token = re.search(r"found '([^']+)'", error.message)
    candidates = [found_token.group(1)] if found_token else []
    if not candidates:
        quoted = re.findall(r"'([^']+)'", error.message)
        candidates.extend(quoted)
        operator = re.search(r"operator (==|!=|<=|>=|&&|\|\||[+\-*/%^<>!])", error.message)
        if operator:
            candidates.insert(0, operator.group(1))
    if error.phase in ("Lexical", "Syntax"):
        if found_token and found_token.group(1) == "<end of input>":
            column = len(source_line) + 1
            end_column = column
        elif column > 0 and column <= len(source_line):
            end_column = column + 1
            if found_token and source_line[column - 1:column - 1 + len(found_token.group(1))] == found_token.group(1):
                end_column = column + len(found_token.group(1))
    else:
        located = False
        for candidate in candidates:
            found = source_line.find(candidate)
            if found >= 0:
                column = found + 1
                end_column = column + len(candidate)
                located = True
                break
        if not located:
            if "residual unit scale" in error.message or "unit scale calculation failed" in error.message:
                operators = list(re.finditer(r"(?<![=<>!])(?:\+|-|\*|/|%|\^)(?![=])", source_line))
                if operators:
                    column = operators[-1].start() + 1
                    end_column = column + 1
            elif "condition" in error.message:
                opening = source_line.find("(")
                if opening >= 0:
                    column = opening + 2
                    while column <= len(source_line) and source_line[column - 1].isspace():
                        column += 1
                    end_column = column + 1
            elif "assign" in error.message:
                assignment = source_line.find("=")
                if assignment >= 0:
                    column = assignment + 2
                    while column <= len(source_line) and source_line[column - 1].isspace():
                        column += 1
                    end_column = column + 1
    cause, suggestion = explain_error(error.phase, error.message)
    return {
        "phase": error.phase,
        "line": error.line,
        "column": column,
        "endColumn": end_column,
        "message": error.message,
        "cause": cause,
        "suggestion": suggestion,
        "sourceLine": source_line,
    }


@app.post("/api/parse")
def parse(request: ParseRequest) -> dict[str, object]:
    try:
        result = analyze_source(request.source)
    except AnalysisError as error:
        lines = request.source.splitlines()
        errors = [error_diagnostic(item, lines) for item in error.errors or [error]]
        if error.phase == "Semantic" and error.semantics_output is not None:
            error.semantics_output["error"] = errors[0]
            error.semantics_output["errors"] = errors
        return {
            "success": False,
            "error": errors[0],
            "errors": errors,
            "grammars": error.grammars,
            "parserOutput": error.parser_output or {
                "status": "blocked",
                "reason": "Lexical analysis failed; no parse tree is available",
            },
            "semanticsOutput": error.semantics_output or {
                "status": "blocked",
                "reason": "Lexical analysis failed; semantic analysis could not run",
            },
        }
    return {
        "success": True,
        "error": None,
        "errors": [],
        "grammars": result.grammars,
        "parserOutput": result.parser_output,
        "semanticsOutput": result.semantics_output,
    }
