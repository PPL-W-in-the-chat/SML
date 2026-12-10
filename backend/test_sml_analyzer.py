import unittest

from sml_analyzer import AnalysisError, analyze_source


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
