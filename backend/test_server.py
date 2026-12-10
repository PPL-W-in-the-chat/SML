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
        self.assertEqual(
            parse(ParseRequest(source="let count = 5;")),
            {"success": True, "error": None},
        )

    def test_parser_reports_first_syntax_error(self) -> None:
        result = parse(ParseRequest(source="let count = 5;\nlet = 6;\nlet = 7;"))
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], {
            "phase": "Syntax", "line": 2,
            "message": "expected binding name, found '='",
        })

    def test_parser_reports_semantic_error(self) -> None:
        result = parse(ParseRequest(source="print(notDeclared);"))
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], {
            "phase": "Semantic", "line": 1,
            "message": "undeclared variable 'notDeclared'",
        })


if __name__ == "__main__":
    unittest.main()
