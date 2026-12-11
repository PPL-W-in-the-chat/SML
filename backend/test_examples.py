import unittest
from pathlib import Path

from backend.lexer import tokenize
from backend.server import ParseRequest, parse


REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = REPOSITORY_ROOT / "examples"


class DemoExampleTests(unittest.TestCase):
    def test_valid_examples_pass_syntax_and_semantics(self) -> None:
        for example in sorted(EXAMPLES.glob("valid_*.sml")):
            with self.subTest(example=example.name):
                result = parse(ParseRequest(source=example.read_text(encoding="utf-8")))
                self.assertTrue(result["success"], result["errors"])
                self.assertEqual(result["parserOutput"]["status"], "passed")
                self.assertEqual(result["semanticsOutput"]["status"], "passed")

    def test_syntax_demo_reports_eight_errors_and_preserves_valid_tail(self) -> None:
        source = (EXAMPLES / "syntax_error.sml").read_text(encoding="utf-8")
        self.assertFalse(any(token.type == "ERR" for token in tokenize(source)))
        result = parse(ParseRequest(source=source))
        self.assertEqual(len(result["errors"]), 8)
        self.assertTrue(all(error["phase"] == "Syntax" for error in result["errors"]))
        self.assertEqual(result["semanticsOutput"]["status"], "blocked")
        tail = result["parserOutput"]["tree"]["children"][-2:]
        self.assertEqual(tail[0]["details"]["name"], "recovered")
        self.assertEqual(tail[1]["kind"], "print")

    def test_semantic_demo_reports_fifteen_independent_errors(self) -> None:
        source = (EXAMPLES / "semantic_error.sml").read_text(encoding="utf-8")
        self.assertFalse(any(token.type == "ERR" for token in tokenize(source)))
        result = parse(ParseRequest(source=source))
        self.assertEqual(result["parserOutput"]["status"], "passed")
        self.assertEqual(result["semanticsOutput"]["status"], "failed")
        self.assertEqual(len(result["errors"]), 15)
        self.assertTrue(all(error["phase"] == "Semantic" for error in result["errors"]))
        lines = [error["line"] for error in result["errors"]]
        self.assertEqual(lines, sorted(lines))
        symbols = {symbol["name"]: symbol for symbol in result["semanticsOutput"]["symbols"]}
        self.assertTrue(symbols["count"]["invalid"])
        self.assertFalse(symbols["recovered"]["invalid"])
        self.assertTrue(symbols["recovered"]["initialized"])

    def test_valid_examples_have_no_lexical_errors(self) -> None:
        for example in sorted(EXAMPLES.glob("valid_*.sml")):
            with self.subTest(example=example.name):
                source = example.read_text(encoding="utf-8")
                errors = [token for token in tokenize(source) if token.type == "ERR"]
                self.assertEqual(errors, [])

    def test_invalid_example_has_only_character_set_errors(self) -> None:
        source = (EXAMPLES / "invalid_lexical_errors.sml").read_text(
            encoding="utf-8"
        )
        errors = [token for token in tokenize(source) if token.type == "ERR"]
        self.assertEqual([token.lexeme for token in errors], ["@", "\\"])

    def test_invalid_example_preserves_parser_ready_sequence(self) -> None:
        source = (EXAMPLES / "invalid_lexical_errors.sml").read_text(
            encoding="utf-8"
        )
        unterminated_comment = source[source.index("/*"):]
        actual = [(token.lexeme, token.type) for token in tokenize(source)]
        self.assertEqual(
            actual,
            [
                ("let", "KW_LET"),
                ("leadingZero", "ID"),
                ("=", "ASG"),
                ("007", "INT"),
                (";", "SEM"),
                ("let", "KW_LET"),
                ("trailingDot", "ID"),
                ("=", "ASG"),
                ("5", "INT"),
                (".", "DOT"),
                (";", "SEM"),
                ("let", "KW_LET"),
                ("_", "UND"),
                ("hidden", "ID"),
                ("=", "ASG"),
                ("1", "INT"),
                (";", "SEM"),
                ("let", "KW_LET"),
                ("badUnit", "ID"),
                ("=", "ASG"),
                ("1", "INT"),
                ("[", "BRK_L"),
                ("kg", "ID"),
                ("/", "AR_DIV"),
                ("m", "ID"),
                ("/", "AR_DIV"),
                ("s", "ID"),
                ("^", "AR_POW"),
                ("2", "INT"),
                ("]", "BRK_R"),
                (";", "SEM"),
                ("let", "KW_LET"),
                ("loneAnd", "ID"),
                ("=", "ASG"),
                ("true", "BOL_T"),
                ("&", "AMP"),
                ("false", "BOL_F"),
                (";", "SEM"),
                ("let", "KW_LET"),
                ("unknownCharacter", "ID"),
                ("=", "ASG"),
                ("2", "INT"),
                ("@", "ERR"),
                ("kg", "ID"),
                (";", "SEM"),
                ("let", "KW_LET"),
                ("escapedString", "ID"),
                ("=", "ASG"),
                ("\\", "ERR"),
                (";", "SEM"),
                (unterminated_comment, "CMT_U"),
                ("", "EOF"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
