from pathlib import Path
import unittest
from main import compile_source

ROOT = Path(__file__).resolve().parents[2]


def run(source):
    return compile_source(source)[0]


def wrap(body):
    return "class A {\n public static void main() {\n" + body + "\n }\n}"


class SemanticTests(unittest.TestCase):
    def test_spec_sample_reports_three_errors(self):
        out = run((ROOT / "phase3" / "inputs" / "phase3_sample.java").read_text())
        self.assertEqual(out[1:], [
            "Semantic Error: Type mismatch at line 5, column 15. Variable 'age' is "
            "declared as int, but a String value was provided.",
            "Semantic Error: Invalid condition in 'if' statement at line 6, column 13. "
            "Expected boolean, but found int.",
            "Semantic Error: Undeclared variable 'total' at line 7, column 13.",
        ])

    def test_valid_programs(self):
        for path in ["phase2/inputs/phase2_valid.java", "phase3/inputs/phase3_valid.java",
                     "phase1/inputs/sample_student.java"]:
            out, code = compile_source((ROOT / path).read_text())
            self.assertEqual(code, 0, out)
            self.assertIn("Semantic Analysis Successful. Program is valid.", out)

    def test_int_widens_to_float_but_not_back(self):
        self.assertIn("Semantic Analysis Successful. Program is valid.",
                      run(wrap("float g = 85;")))
        self.assertTrue(any("Type mismatch" in line for line in run(wrap("int g = 8.5;"))))

    def test_for_variable_not_visible_after_loop(self):
        out = run(wrap("for (int i = 0; i < 3; i = i + 1) { } i = 2;"))
        self.assertEqual(out[1], "Semantic Error: Undeclared variable 'i' at line 3, column 39.")

    def test_local_may_shadow_field_not_parameter(self):
        ok = "class A { int x; public static void main() { int x = 1; } }"
        self.assertIn("Semantic Analysis Successful. Program is valid.", run(ok))
        bad = run("class A { public static void main() {} void f(int p) { { int p; } } }")
        self.assertTrue(bad[1].startswith("Semantic Error: Variable 'p' is already declared"))

    def test_missing_main(self):
        out = run("class A { void f() {} }")
        self.assertIn("Missing entry point", out[1])

    def test_all_error_cases_reported_in_one_run(self):
        out = run((ROOT / "phase3" / "inputs" / "phase3_errors.java").read_text())
        self.assertEqual(len(out) - 1, 27)

    def test_annotated_tree_has_types_and_links(self):
        out = "\n".join(run(wrap("int age = 20; age = age + 1;")))
        self.assertIn("NUMBER '20' (line 3, col 11)  [type: int]", out)
        self.assertIn("IDENTIFIER 'age' (line 3, col 15)  [type: int, "
                      "ref: variable age @ A.main, line 3]", out)

if __name__ == "__main__":
    unittest.main()
