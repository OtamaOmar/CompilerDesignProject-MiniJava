# Mini Java Compiler - Conclusion of all phases

## Summary

The project is a three-phase compiler front end for Mini Java, written in Python with no external libraries. Each phase uses the output of the one before it:

```text
source file -> Phase 1 Lexer -> tokens -> Phase 2 Parser -> parse tree -> Phase 3 Semantic Analyzer -> verdict
```

| Phase | Input | Output | Folder |
| --- | --- | --- | --- |
| 1 - Lexical analysis | Source text | Tokens, lexical errors, identifier symbol table | `phase1/` |
| 2 - Syntax analysis | Tokens | Parse tree, or syntax errors (with recovery) | `phase2/` |
| 3 - Semantic analysis | Parse tree | Scoped symbol table and annotated parse tree, or semantic errors | `phase3/` |

One entry point runs everything: `python main.py [--phase 1|2|3] <file.java>` (default: phase 3). Exit code 0 means no errors, 1 means errors were reported, 2 means the file could not be read.

Each phase folder holds its code, `inputs/`, `expected_outputs/`, `tests/`, `report.pdf` (the 2-page report) and `EXPLANATION.md` (every function and how it works).

## What each phase achieved

- **Phase 1.** Recognizes all keywords (including `main` as its own token MAIN), identifiers, NUMBER, STRING and BOOLEAN literals, operators, delimiters and both comment styles. Reports invalid characters, invalid identifiers, invalid numbers, unclosed strings and unclosed comments with line and column, and keeps scanning after each.
- **Phase 2.** Recursive-descent parser for the full grammar: classes, fields, methods, all statements, and expressions with precedence, calls and array access. It resolves the dangling else, builds a printable parse tree, and recovers from errors in panic mode so one run reports several errors.
- **Phase 3.** Scoped symbol table (global, class, method, block and for scopes), declaration and scope rules, redeclaration rules, entry-point check, type checking of declarations, assignments, operators, conditions, returns, calls and arrays. An error type stops cascading messages. On success it prints the symbol table of every scope and the parse tree annotated with types and symbol links.

## Who made what

| Person | Phase 1 | Phase 2 | Phase 3 |
| --- | --- | --- | --- |
| Omar | `Omar_comments_errors.py` (comments, error reporting), `Omar_token_model.py` (Token) | `Omar_parser_core.py` (tree node, token stream, errors, recovery) | `Omar_symbol_table.py` (symbol table, scopes, compatibility, error format) |
| Hamza | `Hamza_scanner.py` (cursor, scan loop), `Hamza_lexer_output.py` (printing) | `Hamza_declarations_parser.py` (classes, fields, methods, types, parameters) | `Hamza_declarations_checker.py` (two passes, redeclaration, entry point, method scopes) |
| Seif | `Seif_names.py` (keywords, identifiers, symbol table) | `Seif_expressions_parser.py` (expressions), `Seif_parser.py` (joins the parts) | `Seif_expressions_checker.py` (expression types, calls, arrays) |
| Abdelrahman | `Abdelrahman_literals.py` (numbers, strings, booleans, operators, delimiters) | `Abdelrahman_statements_parser.py` (all statements) | `Abdelrahman_statements_checker.py` (statements, conditions, returns), `Abdelrahman_analyzer.py` (joins the parts) |

The root `main.py` is Hamza's for phase 1 and Omar's for phases 2 and 3.

## Verification

- 64 automated tests pass: 50 for phase 1, 6 for phase 2, 8 for phase 3 (`python -m unittest` from the project folder).
- The assignment's phase 3 sample reports exactly the three expected errors with line and column; the full error file reports 27 errors in one run; the phase 2 error file reports 6.
- Valid programs for every phase run cleanly and their output is saved in each `expected_outputs/` folder.

## Limits

- No `&&`, `||` or `!`: Phase 1 defines no tokens for them, and the assignment allows this ("if supported").
- No `new` and no class-typed variables. `static` is recorded but not enforced.
- The operator table of the phase 1 PDF was not available, so the operator lists follow the team's work division and are unverified against the PDF.
- A variable named `main` is not allowed, because `main` is a keyword token.
