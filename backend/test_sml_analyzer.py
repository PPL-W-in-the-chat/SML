import io
import unittest
from unittest.mock import patch

from sml_analyzer import AnalysisError, analyze_source, main
from backend.lexer import CHARACTER, tokenize


class LexicalGateTests(unittest.TestCase):
    def test_analysis_uses_the_shared_lexer(self):
        with patch("sml_analyzer.tokenize", wraps=tokenize) as shared_lexer:
            analyze_source("let value = 1;")
        shared_lexer.assert_called_once_with(
            "let value = 1;", include_numeric_values=False
        )

    def test_unsupported_characters_prevent_parser_and_semantic_analyzer_creation(self):
        for source in ("let value = @;", "let = ;\n\u00e9", 'print("caf\u00e9");', "// \u00e9", "/* \u00e9 */"):
            with self.subTest(source=source), patch("sml_analyzer.Parser") as parser, patch("sml_analyzer.SemanticAnalyzer") as analyzer:
                with self.assertRaises(AnalysisError) as raised:
                    analyze_source(source)
                self.assertEqual(raised.exception.phase, "Lexical")
                parser.assert_not_called()
                analyzer.assert_not_called()

    def test_character_validation_matches_lexer_character_set(self):
        for code in range(128):
            character = chr(code)
            with self.subTest(character=repr(character)):
                if character in CHARACTER:
                    analyze_source("// " + character)
                else:
                    with self.assertRaises(AnalysisError) as raised:
                        analyze_source("// " + character)
                    self.assertEqual(raised.exception.phase, "Lexical")

    def test_lexical_locations_support_all_line_endings(self):
        for newline in ("\n", "\r", "\r\n"):
            with self.subTest(newline=repr(newline)):
                with self.assertRaises(AnalysisError) as raised:
                    analyze_source("let value = 1;" + newline + "// \u00e9")
                self.assertEqual((raised.exception.line, raised.exception.column), (2, 4))

    def test_malformed_supported_forms_remain_syntax_errors(self):
        for source in (
            'print("unfinished',
            'print("line\nbreak");',
            "/* unfinished",
            "let value = 007;",
            "let value = 1 & 2;",
        ):
            with self.subTest(source=source):
                with self.assertRaises(AnalysisError) as raised:
                    analyze_source(source)
                self.assertEqual(raised.exception.phase, "Syntax")

    def test_cli_labels_unsupported_characters_lexical(self):
        with patch("sys.stdin", io.StringIO("let value = @;")), patch("sys.stderr", new_callable=io.StringIO) as stderr:
            self.assertEqual(main([]), 1)
        self.assertIn("Lexical error", stderr.getvalue())


class SemanticRecoveryTests(unittest.TestCase):
    def analyze_errors(self, source):
        with self.assertRaises(AnalysisError) as raised:
            analyze_source(source)
        self.assertEqual(raised.exception.phase, "Semantic")
        self.assertEqual(raised.exception.parser_output["status"], "passed")
        return raised.exception

    def test_five_independent_semantic_errors(self):
        error = self.analyze_errors(
            "let invalid = 5m + 2s;\n"
            "print(missingName);\n"
            'let count: int = "many";\n'
            "const limit: int = 10;\n"
            "limit = 20;\n"
            "break;\n"
            "let valid = 3;"
        )
        self.assertEqual([item.line for item in error.errors], [1, 2, 3, 5, 6])
        self.assertEqual(len(error.semantics_output["errors"]), 5)
        symbols = {item["name"]: item for item in error.semantics_output["symbols"]}
        self.assertTrue(symbols["invalid"]["invalid"])
        self.assertTrue(symbols["count"]["invalid"])
        self.assertTrue(symbols["valid"]["initialized"])

    def test_failed_declarations_suppress_transitive_dependent_errors(self):
        error = self.analyze_errors(
            "let bad = missing;\nlet dependent = bad + 1;\n"
            "print(dependent);\nlet unknown: [bogus] = 2;\n"
            "print(unknown);\nassert 5;"
        )
        self.assertEqual([item.line for item in error.errors], [1, 4, 6])

    def test_later_valid_assignment_recovers_failed_initializer(self):
        error = self.analyze_errors(
            'let value: int = "bad";\nvalue = 3;\nassert value;'
        )
        self.assertEqual([item.line for item in error.errors], [1, 3])
        symbol = error.semantics_output["symbols"][0]
        self.assertFalse(symbol["invalid"])
        self.assertTrue(symbol["initialized"])
        self.assertEqual(symbol["type"], "int")

    def test_redeclaration_does_not_invalidate_original_binding(self):
        error = self.analyze_errors('let value = 1; let value = 2; assert value;')
        self.assertEqual(len(error.errors), 2)
        self.assertIn("redeclaration", error.errors[0].message)
        self.assertIn("assert requires bool", error.errors[1].message)
        self.assertFalse(error.semantics_output["symbols"][0]["invalid"])

    def test_conditions_bodies_and_loop_context_are_checked_independently(self):
        error = self.analyze_errors(
            "while (1) {\nprint(missing); break;\n}\nbreak;\n"
            "for (let i = 0; 2; i += true) {\nassert 3; continue;\n}\ncontinue;"
        )
        self.assertEqual([item.line for item in error.errors], [1, 2, 4, 5, 5, 6, 8])
        self.assertEqual(sum("only valid inside a loop" in item.message for item in error.errors), 2)

    def test_bad_for_initializer_does_not_hide_unrelated_body_errors(self):
        error = self.analyze_errors(
            "for (let i = missing; i < 3; i++) { assert 1; }\nbreak;"
        )
        self.assertEqual(len(error.errors), 3)
        self.assertIn("undeclared variable", error.errors[0].message)
        self.assertIn("assert requires bool", error.errors[1].message)
        self.assertIn("only valid inside a loop", error.errors[2].message)

    def test_each_branch_is_checked_even_with_invalid_condition(self):
        error = self.analyze_errors(
            "if (missing) { assert 1; } else { print(other); }\nassert 2;"
        )
        self.assertEqual(len(error.errors), 4)
        self.assertIn("missing", error.errors[0].message)
        self.assertIn("assert requires bool", error.errors[1].message)
        self.assertIn("other", error.errors[2].message)

    def test_branch_type_conflicts_do_not_hide_other_conflicts(self):
        error = self.analyze_errors(
            "let a; let b;\n"
            'if (true) { a = 1; b = 2; } else { a = "bad"; b = false; }\n'
            "print(a); print(b);\nassert 3;"
        )
        self.assertEqual([item.line for item in error.errors], [2, 2, 4])
        self.assertTrue(all("branches assign incompatible" in item.message for item in error.errors[:2]))

    def test_branch_recovery_does_not_initialize_value_on_every_path(self):
        error = self.analyze_errors(
            'let value: int;\nif (true) { value = "bad"; } else { value = 2; }\nprint(value);'
        )
        self.assertEqual([item.line for item in error.errors], [2, 3])
        self.assertIn("used before it has a value", error.errors[1].message)

    def test_loop_recovery_restores_definite_assignment(self):
        error = self.analyze_errors(
            'let value: int;\nwhile (true) { value = 1; assert 2; }\nprint(value);'
        )
        self.assertEqual([item.line for item in error.errors], [2, 3])
        self.assertIn("used before it has a value", error.errors[1].message)

    def test_bad_signatures_do_not_block_other_functions_or_cascade_at_calls(self):
        error = self.analyze_errors(
            "fn broken(x: int, x: int): int { return x; }\n"
            "fn unknown(x: [bogus]): int { return x; }\n"
            'fn good(): int { assert 1; return "bad"; }\n'
            "let bad = broken(1, 2); print(bad);\n"
            "let other = unknown(1);\nassert 3;"
        )
        self.assertEqual([item.line for item in error.errors], [1, 2, 3, 3, 6])
        self.assertEqual([item["name"] for item in error.semantics_output["functions"]], ["good"])

    def test_function_checks_do_not_leak_global_initialization(self):
        error = self.analyze_errors(
            "let value: int;\n"
            "fn first() { value = 1; assert 2; }\n"
            "fn second() { print(value); assert 3; }"
        )
        self.assertEqual([item.line for item in error.errors], [2, 3, 3])
        self.assertFalse(error.semantics_output["symbols"][0]["initialized"])

    def test_cli_prints_all_semantic_errors(self):
        with patch("sys.stdin", io.StringIO("assert 1;\nbreak;")), patch("sys.stderr", new_callable=io.StringIO) as stderr:
            self.assertEqual(main([]), 1)
        self.assertIn("line 1", stderr.getvalue())
        self.assertIn("line 2", stderr.getvalue())


class SMLAnalyzerTests(unittest.TestCase):
    def test_valid_program_with_units_and_function_contracts(self):
        source = """
fn speed(distance: Length, time: Time): [m/s] {
    return (distance as m) / (time as s);
}
let result = speed(100m, 10s);
print(result);
"""
        analyze_source(source)

    def test_syntax_error_reports_offending_line(self):
        with self.assertRaises(AnalysisError) as raised:
            analyze_source("let value = 1;\nlet other = (2 + );")
        self.assertEqual(raised.exception.phase, "Syntax")
        self.assertEqual(raised.exception.line, 2)
        self.assertIn("expected an expression", raised.exception.message)

    def test_collects_errors_and_retains_later_valid_statements(self):
        with self.assertRaises(AnalysisError) as raised:
            analyze_source("let a = ;\nlet b = ;\nlet valid = 3;")
        error = raised.exception
        self.assertEqual([item.line for item in error.errors], [1, 2])
        self.assertEqual(error.parser_output["tree"]["children"][0]["details"]["name"], "valid")
        self.assertEqual(error.semantics_output["status"], "blocked")

    def test_missing_semicolon_preserves_next_declaration(self):
        with self.assertRaises(AnalysisError) as raised:
            analyze_source("let a = 1\nlet b = ;\nlet valid = 3;")
        self.assertEqual(len(raised.exception.errors), 2)
        self.assertIn("expected ';'", raised.exception.errors[0].message)
        self.assertIn("expected an expression", raised.exception.errors[1].message)

    def test_recovers_inside_nested_blocks_without_consuming_closing_braces(self):
        with self.assertRaises(AnalysisError) as raised:
            analyze_source("fn check() {\nif (true) { let a = }\nlet b = ;\n}\nlet c = ;")
        error = raised.exception
        self.assertEqual([item.line for item in error.errors], [2, 3, 5])
        self.assertEqual(error.parser_output["tree"]["children"][0]["kind"], "function")

    def test_missing_semicolon_preserves_assignment_and_update_statements(self):
        with self.assertRaises(AnalysisError) as raised:
            analyze_source("let a = 1\na = ;\nlet b = 2\nb++;\nlet c = ;")
        self.assertEqual([item.line for item in raised.exception.errors], [2, 2, 4, 5])
        kinds = [node["kind"] for node in raised.exception.parser_output["tree"]["children"]]
        self.assertEqual(kinds, ["update_statement"])

    def test_recovers_past_unexpected_tokens_and_stray_closing_braces(self):
        with self.assertRaises(AnalysisError) as raised:
            analyze_source("}\nelse;\nlet a = ;\nlet valid = 3;")
        self.assertEqual([item.line for item in raised.exception.errors], [1, 2, 3])
        self.assertEqual(raised.exception.parser_output["tree"]["children"][0]["details"]["name"], "valid")

    def test_malformed_function_body_is_not_promoted_to_top_level(self):
        with self.assertRaises(AnalysisError) as raised:
            analyze_source("fn broken( { let hidden = 1; { print(2); } }\nlet next = ;")
        self.assertEqual([item.line for item in raised.exception.errors], [1, 2])
        self.assertNotIn("children", raised.exception.parser_output["tree"])

    def test_reports_unclosed_block_after_earlier_error(self):
        with self.assertRaises(AnalysisError) as raised:
            analyze_source("if (true) { let a = ;")
        self.assertEqual(len(raised.exception.errors), 2)
        self.assertIn("expected '}'", raised.exception.errors[1].message)

    def test_for_header_semicolons_do_not_create_follow_on_errors(self):
        with self.assertRaises(AnalysisError) as raised:
            analyze_source("for (let i = ; i < 3; i++) { print(i); }\nlet next = ;")
        self.assertEqual([item.line for item in raised.exception.errors], [1, 2])
        self.assertNotIn("children", raised.exception.parser_output["tree"])

    def test_cli_prints_all_syntax_errors(self):
        with patch("sys.stdin", io.StringIO("let a = ;\nlet b = ;")), patch("sys.stderr", new_callable=io.StringIO) as stderr:
            self.assertEqual(main([]), 1)
        self.assertIn("line 1", stderr.getvalue())
        self.assertIn("line 2", stderr.getvalue())

    def test_quantity_magnitude_must_touch_unit(self):
        with self.assertRaisesRegex(AnalysisError, "expected ';'"):
            analyze_source("let distance = 100 m;")

    def test_relational_comparison_cannot_chain(self):
        with self.assertRaisesRegex(AnalysisError, "cannot be chained"):
            analyze_source("let result = 1 < 2 < 3;")

    def test_undeclared_name_is_a_semantic_error(self):
        with self.assertRaises(AnalysisError) as raised:
            analyze_source("print(notDeclared);")
        self.assertEqual(raised.exception.phase, "Semantic")
        self.assertEqual(raised.exception.line, 1)
        self.assertIn("undeclared variable", raised.exception.message)

    def test_incompatible_dimensions_are_rejected(self):
        with self.assertRaisesRegex(AnalysisError, "matching dimensions"):
            analyze_source("let invalid = 5m + 2s;")

    def test_unit_scale_requires_explicit_conversion(self):
        with self.assertRaisesRegex(AnalysisError, "residual unit scale"):
            analyze_source("let invalid = 1km / 1m;")
        analyze_source("let valid = (1km as m) / 1m;")

    def test_definite_assignment_merges_if_branches(self):
        analyze_source("let value: int; if (true) { value = 1; } else { value = 2; } print(value);")
        with self.assertRaisesRegex(AnalysisError, "used before it has a value"):
            analyze_source("let value: int; if (true) { value = 1; } print(value);")

    def test_loop_body_does_not_guarantee_initialization(self):
        with self.assertRaisesRegex(AnalysisError, "used before it has a value"):
            analyze_source("let value: int; while (false) { value = 1; } print(value);")

    def test_input_requires_known_target_type(self):
        analyze_source("let count: int = input(); count = input();")
        with self.assertRaisesRegex(AnalysisError, "known primitive type or exact unit"):
            analyze_source("let value = input();")

    def test_break_outside_loop_is_rejected(self):
        with self.assertRaisesRegex(AnalysisError, "only valid inside a loop"):
            analyze_source("break;")


if __name__ == "__main__":
    unittest.main()
