import unittest
from main import compile_source
from phase1.Hamza_scanner import Lexer
from phase2.Seif_parser import Parser



def parse(source):
    lexer = Lexer(source)
    lexer.scan()
    parser = Parser(lexer.tokens)
    return parser.parse_program(), parser.errors


def run(source):
    return compile_source(source)[0]


def wrap(body):
    return "class A {\n public static void main() {\n" + body + "\n }\n}"


class ParserTests(unittest.TestCase):
    def test_spec_sample_parses(self):
        tree, errors = parse(wrap("int age = 20; if (age >= 18) { age = age + 1; }"))
        self.assertEqual(errors, [])
        self.assertIn("IfStmt", "\n".join(tree.render()))

    def test_missing_semicolon_then_continues(self):
        _, errors = parse(wrap("int age = 20\n if (age) { x 5; }"))
        self.assertEqual(errors[0].format(),
                         "Syntax Error: Expected ';' at line 4, column 2, but found 'if'.")
        self.assertEqual(len(errors), 2)  # the second statement is still checked

    def test_dangling_else_binds_to_nearest_if(self):
        tree, errors = parse(wrap("if (a) if (b) x = 1; else x = 2;"))
        self.assertEqual(errors, [])
        outer = tree.children[0].children[3].children[0].children[6].children[1].children[0]
        self.assertEqual(len(outer.children), 5)          # outer if: no else
        self.assertEqual(len(outer.children[4].children), 7)  # inner if: has else

    def test_precedence_multiplication_binds_tighter(self):
        tree, _ = parse(wrap("x = 1 + 2 * 3;"))
        assign = tree.children[0].children[3].children[0].children[6].children[1].children[0]
        self.assertEqual(assign.children[2].name, "AdditiveExpr")
        self.assertEqual(assign.children[2].children[2].name, "MultiplicativeExpr")

    def test_never_crashes_on_broken_input(self):
        for source in ["", "class", "class A {", "class A { void f( { x = ; } }",
                       "}}}", "class A { int ; } class B { }", wrap("for (;;) {}")]:
            parse(source)

    def test_lexical_errors_still_reported(self):
        out = run(wrap("int x = 10 @ 5;"))
        self.assertIn("Error: Invalid character '@' at line 3, column 12.", out)

if __name__ == "__main__":
    unittest.main()
