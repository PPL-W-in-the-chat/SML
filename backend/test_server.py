import json
import unittest

from backend.server import AnalyzeRequest, ParseRequest, analyze, health, parse


class AnalyzerApiContractTests(unittest.TestCase):
    def test_health(self) -> None:
        self.assertEqual(health(), {"status": "ok"})

    def test_analysis_separates_tokens_and_errors(self) -> None:
        result = analyze(
            AnalyzeRequest(source="let distance = 100m;\nlet invalid = @;")
        )

        self.assertGreater(len(result["tokens"]), 0)
        self.assertEqual(len(result["errors"]), 1)
        self.assertEqual(result["errors"][0]["type"], "ERR")
        self.assertEqual(result["errors"][0]["line"], 2)
        self.assertNotIn("EOF", [token["type"] for token in result["tokens"]])

    def test_camel_case_comments_option(self) -> None:
        request = AnalyzeRequest.model_validate(
            {"source": "// retained", "keepComments": True}
        )
        result = analyze(request)

        self.assertEqual(result["tokens"][0]["type"], "CMT")

    def test_parser_success(self) -> None:
        result = parse(ParseRequest(source=(
            "fn speed(distance: Length, time: Time): [m/s] { "
            "return (distance as m) / (time as s); } "
            "let count = 5;"
        )))
        json.dumps(result)
        self.assertTrue(result["success"])
        self.assertIsNone(result["error"])
        self.assertIn("DeclarationStatement ::= Declaration ';'", result["grammars"])
        self.assertEqual(result["parserOutput"]["status"], "passed")
        self.assertEqual(result["parserOutput"]["tree"]["children"][0]["kind"], "function")
        self.assertEqual(result["semanticsOutput"]["status"], "passed")
        self.assertEqual(result["semanticsOutput"]["symbols"][0]["name"], "count")
        self.assertEqual(result["semanticsOutput"]["functions"][0]["name"], "speed")

    def test_parser_reports_first_syntax_error(self) -> None:
        result = parse(ParseRequest(source="let count = 5;\nlet = 6;\nlet = 7;"))
        self.assertFalse(result["success"])
        self.assertEqual(result["error"]["phase"], "Syntax")
        self.assertEqual(result["error"]["line"], 2)
        self.assertEqual(result["error"]["column"], 5)
        self.assertEqual(result["error"]["message"], "expected binding name, found '='")
        self.assertEqual(result["error"]["sourceLine"], "let = 6;")
        self.assertIn("expected", result["error"]["cause"])
        self.assertIn("Program ::= { FunctionDeclaration | Statement }", result["grammars"])
        self.assertEqual(result["parserOutput"]["status"], "failed")
        self.assertEqual(result["semanticsOutput"]["status"], "blocked")

    def test_parser_reports_semantic_error(self) -> None:
        result = parse(ParseRequest(source="print(notDeclared);"))
        self.assertFalse(result["success"])
        self.assertEqual(result["error"]["phase"], "Semantic")
        self.assertEqual(result["error"]["line"], 1)
        self.assertEqual(result["error"]["column"], 7)
        self.assertEqual(result["error"]["message"], "undeclared variable 'notDeclared'")
        self.assertEqual(result["error"]["sourceLine"], "print(notDeclared);")
        self.assertIn("declared", result["error"]["cause"])
        self.assertEqual(result["parserOutput"]["status"], "passed")
        self.assertEqual(result["semanticsOutput"]["status"], "failed")

    def test_semantic_output_reports_type_error_location(self) -> None:
        result = parse(ParseRequest(source="let invalid = 5m + 2s;"))
        self.assertEqual(result["error"]["phase"], "Semantic")
        self.assertEqual(result["error"]["line"], 1)
        self.assertEqual(result["error"]["column"], 18)
        self.assertEqual(result["semanticsOutput"]["status"], "failed")
        self.assertEqual(result["semanticsOutput"]["error"]["column"], 18)
        self.assertEqual(result["parserOutput"]["status"], "passed")

    def test_lexical_error_blocks_parser_and_semantics_outputs(self) -> None:
        result = parse(ParseRequest(source="let value = @;"))
        self.assertEqual(result["error"]["phase"], "Syntax")
        self.assertEqual(result["error"]["column"], 13)
        self.assertEqual(result["parserOutput"]["status"], "blocked")
        self.assertEqual(result["semanticsOutput"]["status"], "blocked")

    def test_missing_semicolon_diagnostic_explains_and_points_to_next_statement(self) -> None:
        result = parse(ParseRequest(source="let total = 5\nprint(total);"))
        self.assertEqual(result["error"]["phase"], "Syntax")
        self.assertEqual(result["error"]["line"], 2)
        self.assertEqual(result["error"]["column"], 1)
        self.assertEqual(result["error"]["endColumn"], 6)
        self.assertIn("missing its semicolon", result["error"]["cause"])
        self.assertIn("before the highlighted token", result["error"]["suggestion"])


if __name__ == "__main__":
    unittest.main()
