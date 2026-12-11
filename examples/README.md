# Demo inputs

Paste a whole file into the website, then select Lexer, Parser, or Semantics
and analyze it. These tools check source code; they do not execute it.

## Suggested demo order

| File | What to demonstrate | Expected result |
| --- | --- | --- |
| `valid_comments.sml` | Comments, comment delimiters inside text, and comments between tokens | All analyzers pass |
| `valid_operators.sml` | Assignments, arithmetic precedence, separate comparisons, logic, and updates | All analyzers pass |
| `valid_control_flow.sml` | Typed functions, calls, returns, if/else-if/else, loops, break/continue, and definite assignment | All analyzers pass |
| `valid_units.sml` | Named dimensions, exact units, explicit conversions, compound units, and dimensionless ratios | All analyzers pass |
| `syntax_error.sml` | Multiple errors and recovery at statement/block boundaries | Lexer passes; Parser reports 8 syntax errors; semantics is blocked |
| `semantic_error.sml` | Independent semantic failures and suppression of dependent errors | Lexer and Parser pass; Semantics reports 15 semantic errors |
| `invalid_lexical_errors.sml` | Unsupported characters and earlier-stage blocking | Lexer reports 2 lexical errors; Parser and Semantics stop at the first lexical error and explain that analysis is blocked |

For either multiple-error file, enable **Show one error at a time**, use
**Next** and **Back**, then disable it to restore the scrollable full list.
The parser's **Followed Grammars** view shows productions reached before and
after recoverable syntax errors. Its Diagnostics view also reports semantic
errors when the syntax is valid; use Semantics to focus on that stage.

## Syntax error cases

`syntax_error.sml` labels each case in a comment. Each produces one diagnostic
when the whole file is analyzed:

| Case | Error |
| --- | --- |
| 1 | Missing semicolon; the diagnostic points to the next statement |
| 2 | Missing binding name |
| 3 | Missing expression after an operator |
| 4 | A space separates a quantity's magnitude and unit |
| 5 | Chained equality comparison |
| 6 | Missing print argument after a comma |
| 7 | Missing initializer inside a block |
| 8 | Missing initializer inside a for header |

The valid `recovered` declaration and print at the end are still parsed.
Case 7 also checks that recovery leaves the block's closing brace intact;
case 8 checks that for-header semicolons do not generate extra errors.

## Semantic error cases

`semantic_error.sml` has valid syntax. Each numbered case produces one semantic
diagnostic, reported in source order:

| Case | Error |
| --- | --- |
| 1 | Adding quantities with different dimensions |
| 2 | Using an undeclared variable |
| 3 | Initializing an integer with text |
| 4 | Reassigning a constant |
| 5 | Reading an uninitialized variable |
| 6 | Redeclaring a value in the same scope |
| 7 | Break outside a loop |
| 8 | Return outside a function |
| 9 | Non-boolean condition |
| 10 | Conversion to an incompatible dimension |
| 11 | Combining unit scales without explicit conversion |
| 12 | Input without a known target type |
| 13 | Function argument type mismatch |
| 14 | Function argument count mismatch |
| 15 | Function return type mismatch |

The later `print(count)` intentionally produces no extra diagnostic: its
declaration already failed. The valid `recovered` declaration at the end is
still checked. To demonstrate a fix, replace the offending expression or
statement in one numbered case and analyze again; its diagnostic disappears.

## Lexical error fixture

`invalid_lexical_errors.sml` is retained as a lexer regression fixture. It
contains exactly two characters outside the SML character set: `@` and `\`.
The leading-zero number, trailing dot, leading underscore, malformed unit
expression, lone `&`, and unterminated block comment are preserved by the
lexer as ordinary or recovery tokens. The parser does not reach those syntax
checks while unsupported characters remain anywhere in the file.

## Command-line checks

Run these commands from the repository root:

```powershell
python -m backend.sml_analyzer examples/valid_units.sml
python -m backend.sml_analyzer examples/valid_control_flow.sml
python -m backend.sml_analyzer examples/valid_comments.sml
python -m backend.sml_analyzer examples/valid_operators.sml
python -m backend.sml_analyzer examples/syntax_error.sml
python -m backend.sml_analyzer examples/semantic_error.sml
python -m backend.sml_analyzer examples/invalid_lexical_errors.sml
```

The valid files exit with status `0`; the three error files exit with status
`1`. The analyzer prints all collected syntax or semantic errors, but stops
at the first unsupported character. To inspect lexer tokens and retained
comments separately:

```powershell
python -m backend.lexer examples/valid_comments.sml --comments
python -m backend.lexer examples/invalid_lexical_errors.sml
python -m unittest backend.test_examples
```
