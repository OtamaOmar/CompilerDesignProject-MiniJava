# Phase 1 - Lexical Analyzer: how every file and function works

## 1. What this phase does

The lexer reads a Mini Java source file one character at a time and turns it into a list of **tokens** (each with a type, the text, a line and a column). It skips whitespace and comments, reports lexical errors with their position, and builds a **symbol table** of the identifiers it saw. Phase 2 reads the token list this phase produces.

```text
source text -> CharacterCursor -> Lexer.scan() -> tokens (+ errors, symbol table)
```

No regular expressions, lexer generators or libraries are used. Every rule is plain `if` / `while` code over single characters.

Run it: `python main.py --phase 1 phase1/inputs/sample_student.java`

## 2. Files, work and owner

| File | Work | Made by |
| --- | --- | --- |
| `Hamza_scanner.py` | Cursor with line/column tracking and the main scan loop | Hamza |
| `Seif_names.py` | Keywords, identifiers, symbol table | Seif |
| `Abdelrahman_literals.py` | Numbers, strings, booleans, operators, delimiters | Abdelrahman |
| `Omar_comments_errors.py` | Comments and lexical error reporting | Omar |
| `Hamza_lexer_output.py` | Printing tokens, errors and the symbol table | Hamza |
| `Omar_token_model.py` | The shared Token object | Omar |
| `main.py` (project root) | Command-line entry for all phases; with `--phase 1` it runs the lexer | Hamza (phase 1), Omar (phases 2 and 3) |

## 3. Token types

| Group | Token types |
| --- | --- |
| Keywords | CLASS, PUBLIC, STATIC, VOID, INT, FLOAT, BOOLEAN, CHAR, STRING_TYPE (`String`), IF, ELSE, WHILE, FOR, RETURN, MAIN (`main`) |
| Names and literals | IDENTIFIER, NUMBER, STRING, BOOLEAN (`true` / `false`) |
| Operators | ASSIGN (`=`), MATHOP (`+ - * / %`), LOGOP (`< > <= >= == !=`) |
| Delimiters | LPAR, RPAR, LCUR, RCUR, LSQU, RSQU, SEMICOLON, COMMA, DOT |

The language is case sensitive: `class` is CLASS, `Class` is an IDENTIFIER. The word `boolean` (the type) and the words `true`/`false` (the values) both produce a token named BOOLEAN. Quoted text of any kind is STRING.

## 4. `Omar_token_model.py`

- **`Token.__init__(lexeme, token_type, line, column)`** - stores the four fields every later phase relies on: `lexeme` (the exact text), `tokenType`, `line`, `column` (both start at 1 and mark the first character of the token).
- **`display_lexeme(lexeme)`** - replaces `\r`, `\n` and `\t` with their escaped text so a multi-line lexeme (for example an unclosed comment) prints on one line.

## 5. `Hamza_scanner.py`

### `CharacterCursor`
The cursor is the only thing that moves through the text, so line and column are always correct.

- **`__init__(source)`** - converts `\r\n` and `\r` to `\n`, then starts at index 0, line 1, column 1.
- **`at_end()`** - true when the index is past the last character.
- **`peek(offset=0)`** - returns the character `offset` places ahead without moving; returns `""` past the end. The recognizers use it for lookahead, for example `peek(1)` to tell `/` from `//`.
- **`advance()`** - returns the current character and moves one step. On `\n` the line goes up by one and the column resets to 1; on any other character the column goes up by one. At the end it returns `""`.

### `Lexer`
- **`__init__(source)`** - builds the cursor, the symbol table, the error reporter, and the three recognizers (`NameRecognizer`, `LiteralRecognizer`, `CommentRecognizer`). It keeps two lists: `tokens` (tokens only, given to Phase 2) and `events` (tokens and errors in the order they appeared, used for printing).
- **`scan()`** - the main loop. While characters remain, it looks at the current character and decides, in this fixed order:
  1. **Whitespace** (space, tab, newline, `\v`, `\f`): skip it.
  2. **`/`**: ask `CommentRecognizer.try_skip`. If a comment was skipped, continue (an unclosed-comment error is added to `events`). If it was not a comment, the `/` falls through and becomes a divide operator.
  3. **Quote** (`"` or `'`): `read_string`.
  4. **Digit**: `read_number`.
  5. **Letter or underscore**: `read_word`.
  6. **Anything else**: `read_operator_or_delimiter`. If that returns nothing, the character is illegal: it is consumed and reported as `Invalid character`.

  The order matters: comments are tested before `/` becomes an operator, and digits before letters so `1name` is caught. `scan` returns the token list.

## 6. `Seif_names.py`

- **`SymbolEntry(lexeme, line, column)`** - one identifier: its spelling and where it first appeared. Its type is always IDENTIFIER.
- **`SymbolTable`**
  - **`__init__()`** - starts with an empty list.
  - **`add(lexeme, line, column)`** - searches the list for the same spelling. If found, returns that entry (the first position is kept); otherwise creates and stores a new one. So `age` used ten times is one entry but ten tokens.

### `NameRecognizer`
- **`__init__(symbol_table)`** - stores the table and the keyword dictionary (`"class" -> "CLASS"`, ..., `"main" -> "MAIN"`).
- **`is_letter(c)`** - ASCII `a-z` or `A-Z` only.
- **`is_digit(c)`** - `0-9`.
- **`is_identifier_start(c)`** - letter or `_`.
- **`is_identifier_part(c)`** - letter, digit or `_`.
- **`read_word(cursor, literal_recognizer)`** - remembers the start line and column, then consumes characters while they are identifier parts. The finished word is classified in this order: boolean literal (`true`/`false`, asked from the literal recognizer), keyword (dictionary lookup), otherwise identifier. Only identifiers are added to the symbol table, so keywords and `main` never appear in it.
- **`read_invalid_identifier(cursor, prefix, line, column, errors)`** - called by the number reader when a word starts with digits (`1name`). It keeps consuming identifier characters so the whole bad word becomes one `Invalid identifier` error at the position of its first digit.

## 7. `Abdelrahman_literals.py`

### `LiteralRecognizer`
- **`__init__(errors)`** - keeps the error reporter and builds two tables: two-character operators (`<= >= == !=`, all LOGOP) and one-character tokens (`=`, `+ - * / %`, `< >`, the nine delimiters).
- **`boolean_token(lexeme, line, column)`** - returns a BOOLEAN token for `true` or `false`, otherwise `None`.
- **`read_number(cursor, names)`** - reads digits. Then:
  - `..` right after the digits (like `1..2`) -> invalid number;
  - `.` followed by a digit -> reads the fraction too (`25.5`); if another `.` or a letter follows (`1.2.3`, `1.5x`) -> invalid number;
  - a letter or `_` right after the integer part (`1name`) -> invalid identifier (handed to `read_invalid_identifier`);
  - otherwise returns a NUMBER token. A lone `1.` becomes NUMBER `1` and then a DOT.
  Integers and decimals are both NUMBER; a leading minus is a separate MATHOP token.
- **`read_invalid_number(cursor, names, prefix, line, column)`** - consumes the rest of the malformed number (identifier characters and dots) and reports it as `Invalid number`.
- **`read_string(cursor)`** - remembers the opening quote, then reads until the same quote character appears and returns STRING (the lexeme includes the quotes). A backslash protects the next character, so `\"` does not end the string. If the line ends or the file ends first, it reports `Unclosed string` at the opening quote. The newline is not consumed, so scanning continues on the next line.
- **`read_operator_or_delimiter(cursor)`** - first tests the two-character pair (so `>=` is one LOGOP and not `>` plus `=`), then the single character. Returns `None` if the character is not in either table.

## 8. `Omar_comments_errors.py`

- **`LexicalError(message, lexeme, line, column)`** - one error record.
  - **`format()`** - returns `Error: <message> '<lexeme>' at line L, column C.` using `display_lexeme` for the text.
- **`ErrorReporter`**
  - **`__init__()`** - starts with an empty `errors` list.
  - **`report(message, lexeme, line, column)`** - creates a `LexicalError`, stores it and returns it, so the scanner can also place it in `events`.
- **`CommentRecognizer`**
  - **`__init__(errors)`** - keeps the reporter.
  - **`try_skip(cursor)`** - returns `(handled, error)`. For `//` it skips to the end of the line (the newline itself stays). For `/*` it skips to the matching `*/`; if the file ends first it reports `Unclosed comment` at the opening `/*` with the swallowed text, and the rest of the file belongs to the comment. If the `/` starts neither, it returns `(False, None)` and consumes nothing.

## 9. `Hamza_lexer_output.py`

- **`print_results(lexer)`** - goes through `events` in order. A token prints as `Lexeme: <text>, Token: <TYPE>`; an error prints its `format()` line. Then it prints `Symbol Table:` with one line per identifier (`Lexeme`, `Token`, `First line`, `First column`), or `(empty)`. The table is printed even when there are errors.

## 10. `main.py` (phase 1 path)

With `--phase 1`, `main()` reads the file (UTF-8, BOM allowed), builds a `Lexer`, runs `scan()`, calls `print_results`, and exits with code 0 (no lexical errors), 1 (errors found) or 2 (file could not be read).

## 11. Error handling summary

| Error | Example | What happens next |
| --- | --- | --- |
| Invalid character | `@` | One character is consumed; scanning continues |
| Invalid identifier | `1name` | The whole word is one error; no partial token |
| Invalid number | `1.2.3` | The whole malformed number is one error |
| Unclosed string | `"Ali;` | Error at the opening quote; scanning resumes next line |
| Unclosed comment | `/* ...` | Error at the opening `/*`; the rest of the file is the comment |

Every error carries the line and column where the problem starts, and scanning never stops at the first error.

## 12. Worked example

`int age = 20;` produces:

```text
Lexeme: int, Token: INT
Lexeme: age, Token: IDENTIFIER
Lexeme: =, Token: ASSIGN
Lexeme: 20, Token: NUMBER
Lexeme: ;, Token: SEMICOLON
```

`int` is read by `read_word` (keyword), `age` by `read_word` (identifier, stored in the symbol table at line 1, column 5), `=` by `read_operator_or_delimiter`, `20` by `read_number`, and `;` by `read_operator_or_delimiter`.

## 13. Test files

| File | Purpose |
| --- | --- |
| `inputs/sample_student.java` | The assignment sample: 45 tokens, 4 identifiers, no errors |
| `inputs/all_tokens.java` | Every token type; no lexical errors |
| `inputs/person2_demo.java` | Keyword and identifier cases; one deliberate error (`1name`) |
| `inputs/error_cases.java` | Five deliberate errors with recovery |
| `expected_outputs/*.txt` | Saved output of each input |
| `tests/test_lexer.py` | 50 automated tests (`python -m unittest phase1.tests.test_lexer`) |
