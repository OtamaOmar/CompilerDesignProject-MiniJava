# Phase 2 - Syntax Analyzer: how every file and function works

## 1. What this phase does

The parser takes the **token list** from Phase 1 and checks that the tokens follow the Mini Java grammar. If they do, it builds a **parse tree** (the structure of the program) and prints it. If they do not, it reports each syntax error with line and column and keeps parsing, so several errors can be found in one run.

```text
tokens (Phase 1) -> Parser.parse_program() -> ParseNode tree  (+ syntax errors)
```

The technique is **recursive descent**: one method per grammar rule, one token of lookahead. No parser generator is used.

Run it: `python main.py --phase 2 phase2/inputs/phase2_valid.java`

## 2. Files, work and owner

| File | Work | Made by |
| --- | --- | --- |
| `Omar_parser_core.py` | Parse tree node, token stream, syntax errors, panic-mode recovery | Omar |
| `Hamza_declarations_parser.py` | Program, classes, fields, methods, modifiers, types, parameters | Hamza |
| `Abdelrahman_statements_parser.py` | Blocks and all statements (declaration, assignment, if, while, for, return) | Abdelrahman |
| `Seif_expressions_parser.py` | Expressions: precedence, calls, array access, arguments | Seif |
| `Seif_parser.py` | Joins the four parts into one `Parser` class | Seif |
| `main.py` (project root) | Runs lexer, parser and prints the result (`compile_source`) | Omar |

## 3. How the four files fit together

`Seif_parser.py` defines `class Parser(ParserCore, DeclarationParser, StatementParser, ExpressionParser)`. Each part is a mixin class, so all methods live on one object and call each other through `self`. For example `parse_statement` (Abdelrahman) calls `parse_expression` (Seif), which can call `parse_arg_list`, and `parse_member` (Hamza) calls `parse_block` (Abdelrahman).

## 4. The grammar (EBNF)

`{ }` means zero or more, `[ ]` means optional.

```text
Program        -> ClassDecl { ClassDecl }
ClassDecl      -> CLASS IDENTIFIER LCUR MemberList RCUR
MemberList     -> { Member }
Member         -> FieldDecl | MethodDecl
FieldDecl      -> Modifiers Type IDENTIFIER [ ASSIGN Expression ] SEMICOLON
MethodDecl     -> Modifiers ReturnType MethodName LPAR ParamList RPAR Block
MethodName     -> IDENTIFIER | MAIN
Modifiers      -> { PUBLIC | STATIC }
ReturnType     -> VOID | Type
Type           -> (INT | FLOAT | BOOLEAN | CHAR | STRING_TYPE) [ LSQU RSQU ]
ParamList      -> [ Param { COMMA Param } ]
Param          -> Type IDENTIFIER
Block          -> LCUR { Statement } RCUR
Statement      -> VarDecl SEMICOLON | AssignStmt SEMICOLON | ExprStmt SEMICOLON
                | ReturnStmt | IfStmt | WhileStmt | ForStmt | Block
VarDecl        -> Type IDENTIFIER [ ASSIGN Expression ]
AssignStmt     -> (IDENTIFIER | ArrayAccess) ASSIGN Expression
ExprStmt       -> MethodCall
IfStmt         -> IF LPAR Expression RPAR Statement [ ELSE Statement ]
WhileStmt      -> WHILE LPAR Expression RPAR Statement
ForStmt        -> FOR LPAR ForInit SEMICOLON Expression SEMICOLON ForUpdate RPAR Statement
ForInit        -> [ VarDecl | AssignStmt ]
ForUpdate      -> [ AssignStmt | ExprStmt ]
ReturnStmt     -> RETURN [ Expression ] SEMICOLON
Expression     -> Additive { LOGOP Additive }
Additive       -> Multiplicative { ("+" | "-") Multiplicative }
Multiplicative -> Unary { ("*" | "/" | "%") Unary }
Unary          -> "-" Unary | Primary
Primary        -> NUMBER | STRING | BOOLEAN | LPAR Expression RPAR | NameExpr
NameExpr       -> IDENTIFIER | MethodCall | ArrayAccess
MethodCall     -> IDENTIFIER [ DOT IDENTIFIER ] LPAR ArgList RPAR
ArrayAccess    -> IDENTIFIER LSQU Expression RSQU
ArgList        -> [ Expression { COMMA Expression } ]
```

Precedence, lowest first: comparison, `+ -`, `* / %`, unary minus. All binary operators are left associative. Loops (`{ }`) replace left recursion, which recursive descent cannot handle. The language has no `&&`, `||` or `!` because Phase 1 has no tokens for them.

## 5. `Omar_parser_core.py`

### `ParseFailure` and `TYPE_TOKENS`
- **`ParseFailure`** - an exception with no data. `error()` raises it after recording an error; the nearest recovery point catches it.
- **`TYPE_TOKENS`** - `INT, FLOAT, BOOLEAN, CHAR, STRING_TYPE`: the tokens that can start a type.

### `ParseNode` - one tree node
- **`__init__(name, children, token)`** - `name` is the rule (`IfStmt`) or, for a leaf, the token type (`NUMBER`). `token` is set only on leaves. `type` and `symbol` start empty; Phase 3 fills them.
- **`add(child)`** - appends a child and returns it.
- **`first_token()`** - the token of this node, or the first token found going down the children. Used to give errors a line and column.
- **`label()`** - the text printed for the node: the name; for a leaf also the lexeme, line and column; and, once Phase 3 has annotated it, `[type: ..., ref: ...]`.
- **`render(depth)`** - returns the subtree as a list of lines, two spaces of indent per level.

### `SyntaxErrorInfo`
- **`__init__(message, line, column)`** - one syntax error.
- **`format()`** - returns `Syntax Error: <message>`. The message already contains the position.

### `ParserCore` - reading tokens and handling errors
- **`__init__(tokens)`** - copies the token list and appends an `EOF` token just after the last real token, so reading past the end is safe. Starts at position 0 with no errors.
- **`peek(offset)`** - the token `offset` ahead without consuming it (the last token, EOF, if past the end).
- **`check(*types)`** - true if the current token's type is one of `types`.
- **`advance()`** - returns the current token and moves on; never moves past EOF.
- **`leaf()`** - consumes the current token and wraps it in a leaf `ParseNode`.
- **`expect(type, description)`** - if the current token has `type`, consume it as a leaf; otherwise record an error and raise `ParseFailure`.
- **`error(expected, token)`** - records `Expected <expected> at line L, column C, but found '<lexeme>'.` (or `end of file`) and raises `ParseFailure`.
- **`synchronize(stop_types, start_pos)`** - panic-mode recovery (see section 9).

## 6. `Hamza_declarations_parser.py` - `DeclarationParser`

- **`parse_program()`** - an empty file is an error (`Expected 'class'`). Otherwise it parses classes one after another until EOF. If a class fails, it skips tokens to the next `class` keyword (at least one token, so it cannot loop forever) and carries on.
- **`parse_class()`** - `class`, name, `{`, member list, `}`.
- **`parse_member_list()`** - loops until `}`, EOF or a stray `class`. Each member is parsed inside `try`; on `ParseFailure` it calls `synchronize` with the member stop tokens (`public static void }` and the type keywords) and continues with the next member.
- **`parse_member()`** - reads modifiers first. If the next token is `void`, it is a method. Otherwise it reads a type, then a name (IDENTIFIER or MAIN). If `(` follows, it is a method; if not, it is a field: optional `= expression`, then `;`. A name of `main` that is not followed by `(` is an error, because `main` can only name a method. The tree is a `FieldDecl` or a `MethodDecl`.
- **`parse_method_name()`** - accepts MAIN or IDENTIFIER, otherwise reports `Expected method name`.
- **`parse_method_rest(modifiers, return_type, name)`** - builds `MethodDecl` with children Modifiers, ReturnType, MethodName, `(`, ParamList, `)`, Block.
- **`parse_modifiers()`** - collects any number of `public` / `static`.
- **`parse_type()`** - a type keyword, optionally followed by `[` `]` for an array. Reports `Expected a type` otherwise.
- **`parse_param_list()`** - empty when `)` is next; otherwise one parameter, then more after each comma.
- **`parse_param()`** - a type and a name.

## 7. `Abdelrahman_statements_parser.py` - `StatementParser`

- **`parse_block()`** - `{`, then statements until `}` or EOF, then `}`. Each statement is parsed inside `try`; on failure `synchronize` skips to a safe point (see section 9) and the next statement is attempted. Because the recovery sits in the innermost block, an error in one statement does not lose the rest of the block.
- **`parse_statement()`** - chooses by the first token: `{` block, `if`, `while`, `for`, `return`; anything else is a *simple statement* that must end with `;`.
- **`parse_simple_statement(allow_declaration)`** - a type keyword starts a `VarDecl` (rejected in a for-update, where `allow_declaration` is false). Otherwise the statement begins with an expression. If `=` follows, the expression must be an identifier or array element (else `Expected a variable before '='`) and the result is an `AssignStmt`; if it is a method call alone, an `ExprStmt`; anything else reports `Expected '='`.
- **`parse_var_decl()`** - type, name, optional `= expression`.
- **`parse_condition()`** - parses an expression but first rejects `)` or `;` with `Expected a condition`, which catches `if ()`.
- **`parse_if()`** - `if ( condition ) statement`, then, if `else` follows, `else statement`. **Dangling else:** the inner `parse_if` runs first and checks for `else` right after its own statement, so an `else` always attaches to the nearest `if`.
- **`parse_while()`** - `while ( condition ) statement`.
- **`parse_for()`** - `for (` ForInit `;` condition `;` ForUpdate `)` statement. ForInit may be empty or hold a declaration or assignment; ForUpdate may be empty or hold an assignment or call.
- **`parse_return()`** - `return`, an optional expression (absent if `;` is next), then `;`.

## 8. `Seif_expressions_parser.py` - `ExpressionParser`

One method per precedence level; each parses the next-higher level and then loops while its own operators follow. This gives left associativity: `1 - 2 - 3` becomes `(1 - 2) - 3`.

- **`parse_expression()`** - additive expressions joined by LOGOP (`< > <= >= == !=`). Node: `RelationalExpr`.
- **`is_mathop(operators)`** - true when the current token is a MATHOP whose text is in the given set. Needed because `+ - * / %` all share the token type MATHOP.
- **`parse_additive()`** - `+` and `-`. Node: `AdditiveExpr`.
- **`parse_multiplicative()`** - `*`, `/`, `%`. Node: `MultiplicativeExpr`.
- **`parse_unary()`** - an optional leading `-` (`UnaryExpr`), repeated, then a primary.
- **`parse_primary()`** - NUMBER, STRING or BOOLEAN as a leaf; `( expression )` as `ParenExpr`; an identifier goes to `parse_name`; anything else reports `Expected an expression`.
- **`parse_name()`** - reads an identifier, then looks at the next token: `.` -> `MethodCall` of the form `Class.method(...)`; `(` -> `MethodCall` of the form `method(...)`; `[` -> `ArrayAccess`; otherwise the plain identifier leaf.
- **`parse_call_rest(node)`** - after the `(`: the argument list, then `)`.
- **`parse_arg_list()`** - empty if `)` is next; otherwise one expression, then more after each comma.

A level with no operator returns its operand directly, so `x` is one leaf and not a chain of five empty wrapper nodes.

## 9. Error handling and recovery

**Detection.** Every `expect` and every "expected X" check calls `error`, which records one message and raises `ParseFailure`. Examples:

```text
Syntax Error: Expected ';' at line 4, column 9, but found 'if'.
Syntax Error: Expected a condition at line 4, column 13, but found ')'.
Syntax Error: Expected ')' at line 7, column 24, but found '{'.
```

**Recovery (panic mode).** `ParseFailure` is caught at three levels, so one error costs as little code as possible:

| Level | Where | Stops at |
| --- | --- | --- |
| Statement | `parse_block` | `;` (consumed), or `if while for return { }` or a type keyword (kept) |
| Member | `parse_member_list` | `;` (consumed), or `public static void }` or a type keyword (kept) |
| Class | `parse_program` | the next `class` keyword |

`synchronize(stop_types, start_pos)` skips tokens until it consumes a `;` or reaches a stop token. If the failed construct consumed nothing, it skips one token first, so recovery always moves forward. `phase2/inputs/phase2_errors.java` produces 6 errors in one run.

**Lexical errors.** `compile_source` in `main.py` prints Phase 1 errors first. The parser receives only valid tokens, so it cannot crash on them. If the tokens parse but lexical errors existed, it prints `Syntax analysis stopped: fix the lexical errors first.` and exits with code 1.

## 10. The parse tree

Inner nodes carry a rule name: `Program`, `ClassDecl`, `MemberList`, `FieldDecl`, `MethodDecl`, `MethodName`, `Modifiers`, `ReturnType`, `Type`, `ParamList`, `Param`, `Block`, `StmtList`, `VarDecl`, `AssignStmt`, `ExprStmt`, `IfStmt`, `WhileStmt`, `ForStmt`, `ForInit`, `ForUpdate`, `ReturnStmt`, `RelationalExpr`, `AdditiveExpr`, `MultiplicativeExpr`, `UnaryExpr`, `ParenExpr`, `MethodCall`, `ArrayAccess`, `ArgList`. Leaves carry the token type (`IDENTIFIER`, `NUMBER`, `SEMICOLON`, ...) with the lexeme, line and column.

```text
IfStmt
  IF 'if' (line 4, col 9)
  LPAR '(' (line 4, col 12)
  RelationalExpr
    IDENTIFIER 'age' (line 4, col 13)
    LOGOP '>=' (line 4, col 17)
    NUMBER '18' (line 4, col 20)
  RPAR ')' (line 4, col 22)
  Block ...
```

## 11. `main.py` (phase 2 path)

`compile_source(source, phase)` runs the lexer, prints lexical errors, runs `Parser(tokens).parse_program()`, and then: on syntax errors prints them and returns exit code 1; on success prints `Syntax Analysis Successful.`, a blank line, `Parse Tree:` and the tree (with `--phase 2`). With `--phase 3` it goes on to the semantic analyzer.

## 12. Test files

| File | Purpose |
| --- | --- |
| `inputs/phase2_valid.java` | Fields, methods, nested if/else, while, for, arrays, calls, unary minus |
| `inputs/phase2_errors.java` | Six deliberate syntax errors in one file |
| `expected_outputs/*.txt` | Saved output of each input |
| `tests/test_parser.py` | 6 automated tests: spec sample, recovery, dangling else, precedence, no crashes, lexical errors still reported |
