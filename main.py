# Mini Java compiler entry point: phase 1 (lexer), 2 (parser), 3 (semantic analysis).
import argparse
import sys
from phase1.Hamza_scanner import Lexer
from phase1.Hamza_lexer_output import print_results
from phase2.Seif_parser import Parser
from phase3.Abdelrahman_analyzer import SemanticAnalyzer


# Runs lexing, parsing and (for phase 3) semantic analysis; returns (output lines, exit code).
def compile_source(source, phase=3):
    """Runs phases 2 and 3 and returns (output lines, exit code)."""
    out = []
    lexer = Lexer(source)
    lexer.scan()
    for error in lexer.errors.errors:
        out.append(error.format())

    parser = Parser(lexer.tokens)
    tree = parser.parse_program()
    if parser.errors:
        out.extend(error.format() for error in parser.errors)
        return out, 1
    if lexer.errors.errors:
        out.append("Syntax analysis stopped: fix the lexical errors first.")
        return out, 1
    out.append("Syntax Analysis Successful.")
    if phase == 2:
        out.append("")
        out.append("Parse Tree:")
        out.extend(tree.render())
        return out, 0

    analyzer = SemanticAnalyzer()
    analyzer.analyze(tree)
    if analyzer.errors.messages:
        out.extend(analyzer.errors.messages)
        return out, 1
    out.append("Semantic Analysis Successful. Program is valid.")
    out.append("")
    out.append("Symbol Table:")
    out.extend(analyzer.table.dump())
    out.append("")
    out.append("Annotated Parse Tree:")
    out.extend(tree.render())
    return out, 0


# Command-line entry: reads the input file, runs the chosen phase, prints the result and returns the exit code.
def main(argv=None):
    arg_parser = argparse.ArgumentParser(description="Mini Java compiler")
    arg_parser.add_argument("input_file", help="path to a UTF-8 Mini Java input file")
    arg_parser.add_argument("--phase", type=int, choices=(1, 2, 3), default=3,
                            help="1 = tokens, 2 = parse tree, 3 = full semantic analysis")
    args = arg_parser.parse_args(argv)

    try:
        with open(args.input_file, "r", encoding="utf-8-sig", newline="") as source_file:
            source = source_file.read()
    except (OSError, UnicodeError) as error:
        print(f"Cannot read input file: {error}", file=sys.stderr)
        return 2

    if args.phase == 1:
        lexer = Lexer(source)
        lexer.scan()
        print_results(lexer)
        return 1 if lexer.errors.errors else 0

    lines, code = compile_source(source, args.phase)
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
