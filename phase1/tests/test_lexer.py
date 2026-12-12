import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from phase1.Hamza_lexer_output import print_results
from phase1.Hamza_scanner import CharacterCursor, Lexer
from phase1.Seif_names import SymbolTable

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "phase1" / "inputs"

def scan(source):
    lexer = Lexer(source)
    lexer.scan()
    return lexer

def pairs(lexer):
    return [(token.lexeme, token.tokenType) for token in lexer.tokens]

class NameTests(unittest.TestCase):
    def test_all_keywords(self):
        expected = [
            ("class", "CLASS"), ("public", "PUBLIC"), ("static", "STATIC"),
            ("void", "VOID"), ("int", "INT"), ("float", "FLOAT"),
            ("boolean", "BOOLEAN"), ("char", "CHAR"), ("String", "STRING_TYPE"),
            ("if", "IF"), ("else", "ELSE"), ("while", "WHILE"),
            ("for", "FOR"), ("return", "RETURN"),
        ]
        lexer = scan(" ".join(word for word, token_type in expected))
        self.assertEqual(pairs(lexer), expected)
        self.assertEqual(lexer.symbol_table.entries, [])
        self.assertEqual(lexer.errors.errors, [])

    def test_case_sensitive_class(self):
        lexer = scan("class Class CLASS")
        self.assertEqual(pairs(lexer), [
            ("class", "CLASS"), ("Class", "IDENTIFIER"), ("CLASS", "IDENTIFIER")
        ])
        self.assertEqual([entry.lexeme for entry in lexer.symbol_table.entries],
                         ["Class", "CLASS"])

    def test_valid_identifier_examples(self):
        words = ["age", "studentName", "total_marks", "x1", "_count", "_", "a_1"]
        lexer = scan(" ".join(words))
        self.assertEqual(pairs(lexer), [(word, "IDENTIFIER") for word in words])

    def test_main_has_its_own_token(self):
        self.assertEqual(pairs(scan("main")), [("main", "MAIN")])

    def test_keyword_prefix_is_not_a_keyword(self):
        words = ["className", "int2", "return_value", "StringBuilder", "trueValue"]
        self.assertEqual(pairs(scan(" ".join(words))),
                         [(word, "IDENTIFIER") for word in words])

    def test_booleans_before_identifiers(self):
        lexer = scan("true false True FALSE true_ false1")
        self.assertEqual(pairs(lexer), [
            ("true", "BOOLEAN"), ("false", "BOOLEAN"),
            ("True", "IDENTIFIER"), ("FALSE", "IDENTIFIER"),
            ("true_", "IDENTIFIER"), ("false1", "IDENTIFIER")
        ])
        self.assertEqual([entry.lexeme for entry in lexer.symbol_table.entries],
                         ["True", "FALSE", "true_", "false1"])

    def test_string_type_and_text(self):
        lexer = scan('String string "String" \'A\'')
        self.assertEqual(pairs(lexer), [
            ("String", "STRING_TYPE"), ("string", "IDENTIFIER"),
            ('"String"', "STRING"), ("'A'", "STRING")
        ])
        self.assertEqual([entry.lexeme for entry in lexer.symbol_table.entries], ["string"])

    def test_first_occurrence_is_preserved(self):
        lexer = scan("  x\nx x\ny x")
        entries = lexer.symbol_table.entries
        self.assertEqual([(e.lexeme, e.tokenType, e.line, e.column) for e in entries],
                         [("x", "IDENTIFIER", 1, 3), ("y", "IDENTIFIER", 3, 1)])
        self.assertEqual(len(lexer.tokens), 5)

    def test_symbol_table_add_does_not_overwrite(self):
        table = SymbolTable()
        first = table.add("age", 2, 9)
        second = table.add("age", 8, 3)
        self.assertIs(first, second)
        self.assertEqual(len(table.entries), 1)
        self.assertEqual((first.line, first.column), (2, 9))

    def test_invalid_identifier_is_one_error(self):
        lexer = scan("1name;")
        self.assertEqual(pairs(lexer), [(";", "SEMICOLON")])
        self.assertEqual(len(lexer.errors.errors), 1)
        error = lexer.errors.errors[0]
        self.assertEqual((error.message, error.lexeme, error.line, error.column),
                         ("Invalid identifier", "1name", 1, 1))
        self.assertEqual(lexer.symbol_table.entries, [])

    def test_invalid_identifier_variants(self):
        for word in ["1_name", "123abc99", "0_", "42class"]:
            with self.subTest(word=word):
                lexer = scan(word + " good")
                self.assertEqual([e.lexeme for e in lexer.errors.errors], [word])
                self.assertEqual(pairs(lexer), [("good", "IDENTIFIER")])
                self.assertEqual([e.lexeme for e in lexer.symbol_table.entries], ["good"])

    def test_class_and_variable_names_both_enter_symbol_table(self):
        lexer = scan("class Student { int age; int age; }")
        self.assertEqual([entry.lexeme for entry in lexer.symbol_table.entries],
                         ["Student", "age"])

class LiteralTests(unittest.TestCase):
    def test_integer_and_decimal_examples(self):
        values = ["10", "0", "25.5", "007", "0.125"]
        lexer = scan(" ".join(values))
        self.assertEqual(pairs(lexer), [(value, "NUMBER") for value in values])
        self.assertEqual(lexer.errors.errors, [])

    def test_signs_are_separate_operators(self):
        self.assertEqual(pairs(scan("-10 +25.5")), [
            ("-", "MATHOP"), ("10", "NUMBER"),
            ("+", "MATHOP"), ("25.5", "NUMBER")
        ])

    def test_second_dot_is_one_error_and_scan_continues(self):
        lexer = scan("1.2.3; next")
        self.assertEqual([e.lexeme for e in lexer.errors.errors], ["1.2.3"])
        self.assertEqual(lexer.errors.errors[0].message, "Invalid number")
        self.assertEqual(pairs(lexer), [(";", "SEMICOLON"), ("next", "IDENTIFIER")])

    def test_other_bad_number_candidates(self):
        for value in ["1..2", "1.2.", "1.2.3.4", "1.2abc", "1.2_3"]:
            with self.subTest(value=value):
                lexer = scan(value + ";")
                self.assertEqual([e.lexeme for e in lexer.errors.errors], [value])
                self.assertEqual(pairs(lexer), [(";", "SEMICOLON")])

    def test_standalone_dot_is_a_delimiter(self):
        self.assertEqual(pairs(scan("obj.field . 12.foo 12. .5")), [
            ("obj", "IDENTIFIER"), (".", "DOT"), ("field", "IDENTIFIER"),
            (".", "DOT"), ("12", "NUMBER"), (".", "DOT"),
            ("foo", "IDENTIFIER"), ("12", "NUMBER"), (".", "DOT"),
            (".", "DOT"), ("5", "NUMBER")
        ])

    def test_both_string_quote_styles_and_empty_strings(self):
        values = ['"Ali"', "'A'", '""', "''", "'hello world'"]
        self.assertEqual(pairs(scan(" ".join(values))),
                         [(value, "STRING") for value in values])

    def test_comment_markers_inside_string_are_text(self):
        lexer = scan('"// not a comment /* @ 1name */"')
        self.assertEqual(len(lexer.tokens), 1)
        self.assertEqual(lexer.tokens[0].tokenType, "STRING")
        self.assertEqual(lexer.errors.errors, [])

    def test_escaped_quotes_and_backslash(self):
        for source in [r'"a\"b"', r"'a\'b'", r'"a\\b"']:
            with self.subTest(source=source):
                lexer = scan(source)
                self.assertEqual(pairs(lexer), [(source, "STRING")])
                self.assertEqual(lexer.errors.errors, [])

    def test_unclosed_string_at_end_of_file(self):
        lexer = scan('  "Ali')
        self.assertEqual(lexer.tokens, [])
        error = lexer.errors.errors[0]
        self.assertEqual((error.message, error.lexeme, error.line, error.column),
                         ("Unclosed string", '"Ali', 1, 3))

    def test_unclosed_string_recovers_at_next_line(self):
        lexer = scan('"Ali\nint x;')
        self.assertEqual([e.lexeme for e in lexer.errors.errors], ['"Ali'])
        self.assertEqual(pairs(lexer), [("int", "INT"), ("x", "IDENTIFIER"),
                                       (";", "SEMICOLON")])
        self.assertEqual((lexer.tokens[0].line, lexer.tokens[0].column), (2, 1))

    def test_backslash_does_not_escape_a_physical_newline(self):
        lexer = scan('"abc\\\nnext')
        self.assertEqual([e.lexeme for e in lexer.errors.errors], ['"abc\\'])
        self.assertEqual(pairs(lexer), [("next", "IDENTIFIER")])

    def test_all_operators_and_longest_match(self):
        source = "= + - * / % < > <= >= == !="
        expected = [
            ("=", "ASSIGN"), ("+", "MATHOP"), ("-", "MATHOP"),
            ("*", "MATHOP"), ("/", "MATHOP"), ("%", "MATHOP"),
            ("<", "LOGOP"), (">", "LOGOP"), ("<=", "LOGOP"),
            (">=", "LOGOP"), ("==", "LOGOP"), ("!=", "LOGOP")
        ]
        self.assertEqual(pairs(scan(source)), expected)

    def test_adjacent_operators_use_longest_available_match(self):
        self.assertEqual(pairs(scan("a>=b==c!=d<=e")), [
            ("a", "IDENTIFIER"), (">=", "LOGOP"), ("b", "IDENTIFIER"),
            ("==", "LOGOP"), ("c", "IDENTIFIER"), ("!=", "LOGOP"),
            ("d", "IDENTIFIER"), ("<=", "LOGOP"), ("e", "IDENTIFIER")
        ])

    def test_all_nine_delimiters(self):
        self.assertEqual(pairs(scan("(){}[];,.")), [
            ("(", "LPAR"), (")", "RPAR"), ("{", "LCUR"), ("}", "RCUR"),
            ("[", "LSQU"), ("]", "RSQU"), (";", "SEMICOLON"),
            (",", "COMMA"), (".", "DOT")
        ])

class CommentAndErrorTests(unittest.TestCase):
    def test_line_comment_skips_tokens_and_errors(self):
        lexer = scan("int x; // @ 1name \"bad\nint y;")
        self.assertEqual(pairs(lexer), [
            ("int", "INT"), ("x", "IDENTIFIER"), (";", "SEMICOLON"),
            ("int", "INT"), ("y", "IDENTIFIER"), (";", "SEMICOLON")
        ])
        self.assertEqual(lexer.errors.errors, [])

    def test_line_comment_at_end_of_file(self):
        lexer = scan("x// final comment")
        self.assertEqual(pairs(lexer), [("x", "IDENTIFIER")])
        self.assertEqual(lexer.errors.errors, [])

    def test_block_comment_and_following_position(self):
        lexer = scan("a/*\n@ 1name \"\n*/b")
        self.assertEqual(pairs(lexer), [("a", "IDENTIFIER"), ("b", "IDENTIFIER")])
        self.assertEqual((lexer.tokens[1].line, lexer.tokens[1].column), (3, 3))
        self.assertEqual(lexer.errors.errors, [])

    def test_empty_and_adjacent_comments(self):
        lexer = scan("/**//**/x/*c*/y")
        self.assertEqual(pairs(lexer), [("x", "IDENTIFIER"), ("y", "IDENTIFIER")])
        self.assertEqual(lexer.errors.errors, [])

    def test_slash_is_division_when_not_a_comment(self):
        self.assertEqual(pairs(scan("x/2 /")), [
            ("x", "IDENTIFIER"), ("/", "MATHOP"), ("2", "NUMBER"), ("/", "MATHOP")
        ])

    def test_unclosed_comment_reports_start(self):
        lexer = scan("x\n  /*bad\nmore")
        self.assertEqual(pairs(lexer), [("x", "IDENTIFIER")])
        error = lexer.errors.errors[0]
        self.assertEqual((error.message, error.lexeme, error.line, error.column),
                         ("Unclosed comment", "/*bad\nmore", 2, 3))

    def test_unclosed_comment_does_not_expose_fake_tokens(self):
        lexer = scan("/* int hidden = 1; @ \"bad")
        self.assertEqual(lexer.tokens, [])
        self.assertEqual(len(lexer.errors.errors), 1)
        self.assertEqual(lexer.symbol_table.entries, [])

    def test_unknown_character_and_recovery(self):
        lexer = scan("int x = 10 @ 5;")
        error = lexer.errors.errors[0]
        self.assertEqual(error.format(),
                         "Error: Invalid character '@' at line 1, column 12.")
        self.assertEqual(pairs(lexer)[-2:], [("5", "NUMBER"), (";", "SEMICOLON")])

    def test_lone_exclamation_is_not_a_listed_operator(self):
        lexer = scan("! != & |")
        self.assertEqual(pairs(lexer), [("!=", "LOGOP")])
        self.assertEqual([e.lexeme for e in lexer.errors.errors], ["!", "&", "|"])

    def test_error_file_has_all_errors_and_recovery(self):
        lexer = scan((INPUTS / "error_cases.java").read_text(encoding="utf-8"))
        self.assertEqual([(e.message, e.line, e.column) for e in lexer.errors.errors], [
            ("Invalid character", 2, 16), ("Invalid identifier", 3, 9),
            ("Invalid number", 4, 19), ("Unclosed string", 5, 19),
            ("Unclosed comment", 8, 5)
        ])
        self.assertIn(("recovered", "IDENTIFIER"), pairs(lexer))
        self.assertIn(("Class", "IDENTIFIER"), pairs(lexer))
        self.assertNotIn("1name", [e.lexeme for e in lexer.symbol_table.entries])

class CursorAndIntegrationTests(unittest.TestCase):
    def test_empty_and_whitespace_inputs(self):
        for source in ["", " \t\n\r\n\v\f"]:
            with self.subTest(source=source):
                lexer = scan(source)
                self.assertEqual(lexer.tokens, [])
                self.assertEqual(lexer.errors.errors, [])
                self.assertEqual(lexer.symbol_table.entries, [])

    def test_windows_and_old_mac_line_endings(self):
        lexer = scan("int x;\r\n  y\rz")
        self.assertEqual([(t.lexeme, t.line, t.column) for t in lexer.tokens], [
            ("int", 1, 1), ("x", 1, 5), (";", 1, 6), ("y", 2, 3), ("z", 3, 1)
        ])

    def test_tabs_count_as_one_character_column(self):
        lexer = scan("\tint\tx;")
        self.assertEqual([(t.lexeme, t.column) for t in lexer.tokens],
                         [("int", 2), ("x", 6), (";", 7)])

    def test_cursor_end_is_safe(self):
        cursor = CharacterCursor("a\nb")
        self.assertEqual(cursor.peek(20), "")
        for expected in ["a", "\n", "b"]:
            self.assertEqual(cursor.advance(), expected)
        self.assertTrue(cursor.at_end())
        self.assertEqual(cursor.advance(), "")
        self.assertEqual((cursor.line, cursor.column), (2, 2))

    def test_sample_student_exact_tokens(self):
        lexer = scan((INPUTS / "sample_student.java").read_text(encoding="utf-8"))
        self.assertEqual(pairs(lexer), [
            ("class", "CLASS"), ("Student", "IDENTIFIER"), ("{", "LCUR"),
            ("public", "PUBLIC"), ("static", "STATIC"), ("void", "VOID"),
            ("main", "MAIN"), ("(", "LPAR"), (")", "RPAR"), ("{", "LCUR"),
            ("int", "INT"), ("age", "IDENTIFIER"), ("=", "ASSIGN"),
            ("20", "NUMBER"), (";", "SEMICOLON"), ("float", "FLOAT"),
            ("grade", "IDENTIFIER"), ("=", "ASSIGN"), ("85.5", "NUMBER"),
            (";", "SEMICOLON"), ("String", "STRING_TYPE"), ("name", "IDENTIFIER"),
            ("=", "ASSIGN"), ('"Ali"', "STRING"), (";", "SEMICOLON"),
            ("if", "IF"), ("(", "LPAR"), ("grade", "IDENTIFIER"), (">=", "LOGOP"),
            ("50", "NUMBER"), (")", "RPAR"), ("{", "LCUR"),
            ("grade", "IDENTIFIER"), ("=", "ASSIGN"), ("grade", "IDENTIFIER"),
            ("+", "MATHOP"), ("5", "NUMBER"), (";", "SEMICOLON"),
            ("}", "RCUR"), ("}", "RCUR"), ("}", "RCUR")
        ])
        self.assertEqual(lexer.errors.errors, [])
        self.assertEqual([(e.lexeme, e.line, e.column) for e in lexer.symbol_table.entries], [
            ("Student", 1, 7), ("age", 3, 13),
            ("grade", 4, 15), ("name", 5, 16)
        ])

    def test_coverage_file_has_no_errors(self):
        lexer = scan((INPUTS / "all_tokens.java").read_text(encoding="utf-8"))
        self.assertEqual(lexer.errors.errors, [])
        implemented = {token.tokenType for token in lexer.tokens}
        expected = {
            "CLASS", "PUBLIC", "STATIC", "VOID", "INT", "FLOAT", "BOOLEAN", "CHAR",
            "STRING_TYPE", "IF", "ELSE", "WHILE", "FOR", "RETURN", "IDENTIFIER",
            "NUMBER", "STRING", "ASSIGN", "MATHOP", "LOGOP", "LPAR", "RPAR", "LCUR",
            "RCUR", "LSQU", "RSQU", "SEMICOLON", "COMMA", "DOT", "MAIN"
        }
        self.assertEqual(implemented, expected)

    def test_person2_demo_rejects_only_bad_identifier(self):
        lexer = scan((INPUTS / "person2_demo.java").read_text(encoding="utf-8"))
        self.assertEqual([e.lexeme for e in lexer.errors.errors], ["1name"])
        self.assertEqual([e.lexeme for e in lexer.symbol_table.entries], [
            "Class", "age", "studentName", "total_marks", "x1", "_count", "active", "name"
        ])

    def test_printed_contract(self):
        lexer = scan("int x=1;")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            print_results(lexer)
        self.assertEqual(output.getvalue(),
            "Lexeme: int, Token: INT\n"
            "Lexeme: x, Token: IDENTIFIER\n"
            "Lexeme: =, Token: ASSIGN\n"
            "Lexeme: 1, Token: NUMBER\n"
            "Lexeme: ;, Token: SEMICOLON\n"
            "\nSymbol Table:\n"
            "Lexeme: x, Token: IDENTIFIER, First line: 1, First column: 5\n")

    def test_error_output_is_one_line_per_event(self):
        lexer = scan("x /* bad\ncomment")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            print_results(lexer)
        self.assertIn("Error: Unclosed comment '/* bad\\ncomment' at line 1, column 3.",
                      output.getvalue())
        self.assertEqual(len(output.getvalue().splitlines()), 5)

    def test_cli_success(self):
        result = subprocess.run([sys.executable, str(ROOT / "main.py"), "--phase", "1",
                                 str(INPUTS / "sample_student.java")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Lexeme: main, Token: MAIN", result.stdout)
        self.assertEqual(result.stderr, "")

    def test_cli_errors_still_print_symbol_table(self):
        result = subprocess.run([sys.executable, str(ROOT / "main.py"), "--phase", "1",
                                 str(INPUTS / "error_cases.java")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Error: Invalid identifier '1name'", result.stdout)
        self.assertIn("Symbol Table:", result.stdout)

    def test_cli_missing_file(self):
        result = subprocess.run([sys.executable, str(ROOT / "main.py"), "--phase", "1",
                                 str(INPUTS / "not_a_file.java")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Cannot read input file:", result.stderr)

    def test_cli_missing_argument(self):
        result = subprocess.run([sys.executable, str(ROOT / "main.py"), "--phase", "1"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)

    def test_cli_utf8_bom_and_path_with_spaces(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "input with spaces.java"
            source.write_text("int x;", encoding="utf-8-sig")
            result = subprocess.run([sys.executable, str(ROOT / "main.py"), "--phase", "1", str(source)],
                                    capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Lexeme: int, Token: INT", result.stdout)
        self.assertNotIn("Error:", result.stdout)

if __name__ == "__main__":
    unittest.main()