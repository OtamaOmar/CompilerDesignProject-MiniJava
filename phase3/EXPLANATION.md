# Phase 3 - Semantic Analyzer: how every file and function works

## 1. What this phase does

The parser (Phase 2) proves the program is shaped correctly. The semantic analyzer proves it **makes sense**: names are declared before use, types match, calls have the right arguments, and so on. It walks the parse tree, keeps a scoped **symbol table**, computes a **type** for every expression, and reports every violation with line and column. On success it prints the symbol table and the parse tree annotated with types and links to symbol-table entries.

```text
parse tree (Phase 2) -> SemanticAnalyzer.analyze() -> errors, or: symbol table dump + annotated tree
```

Run it: `python main.py phase3/inputs/phase3_valid.java` (phase 3 is the default).

## 2. Files, work and owner

| File | Work | Made by |
| --- | --- | --- |
| `Omar_symbol_table.py` | Symbol entries, scopes, the scoped symbol table and its dump, type compatibility, error message format | Omar |
| `Hamza_declarations_checker.py` | Two-pass analysis, declarations, redeclaration rules, entry point, class and method scopes, missing-return check | Hamza |
| `Abdelrahman_statements_checker.py` | Statements: block and for scopes, declarations with initializers, assignments, conditions, returns | Abdelrahman |
| `Seif_expressions_checker.py` | Expression types: literals, identifiers, operators, method calls, arrays | Seif |
| `Abdelrahman_analyzer.py` | Joins the three checkers into one `SemanticAnalyzer` class | Abdelrahman |
| `main.py` (project root) | Runs lexer, parser, analyzer and prints the result (`compile_source`) | Omar |

`SemanticAnalyzer(DeclarationChecker, StatementChecker, ExpressionChecker)` uses mixins like Phase 2, so the checkers call each other through `self`. For example the statement checker calls `expr_type` (Seif), and the declaration checker calls `check_statement_list` (Abdelrahman).

## 3. Design in one page

- **Two passes.** Pass 1 (`collect_*`) declares every class, field and method signature. Pass 2 (`check_*`) checks field initializers and method bodies. A method can therefore call a method that appears later in the file.
- **Scopes.** One for the global level, one per class, one per method (holding parameters and the method body's own variables), one per nested `{ }` block, and one per `for` statement (so the loop variable disappears after the loop).
- **The error type.** An expression that already failed gets the special type `error`, which is compatible with everything. One mistake therefore gives one message, not a chain, and the analyzer never stops at the first error.
- **Types.** `int`, `float`, `boolean`, `char`, `String`, `void` (methods only), arrays written `int[]`, and `error`.

## 4. `Omar_symbol_table.py`

### Helper functions
- **`type_name(type_node)`** - turns a `Type` parse node into text by joining its tokens: `int`, `String`, `int[]`.
- **`a_value(data_type)`** - returns `a String value` or `an int value`, with the right article, for error messages.
- **`compatible(target, source)`** - the single rule used for initializers, assignments, returns and arguments: true if the types are equal, or the target is `float` and the source is `int` (widening), or either side is `error`. Assigning `float` to `int` is not compatible.

### `SymbolEntry` - one declared name
- **`__init__(name, kind, data_type, line, column, param_types)`** - stores `name`, `kind` (class, field, method, parameter, variable), `type`, the `scope` it belongs to (filled in when declared), its `line` and `column`. A method also stores `param_types`, `return_type` and `modifiers`; a class stores `members`, its own scope.
- **`signature()`** - `name(type, type)` for methods. Two methods with the same name but different parameter types are different signatures.
- **`describe()`** - the short text shown in the annotated tree: `variable age @ A.main, line 3`.

### `Scope`
- **`__init__(name, kind, parent)`** - a scope with a name, a kind (global, class, method, block), a link to the enclosing scope and an entry list.
- **`find(name, kinds)`** - looks in this scope only and returns entries with that name and one of those kinds.

### `SymbolTable`
- **`__init__()`** - creates the global scope and makes it current. `all_scopes` remembers every scope ever created, even after leaving it, so the dump can print them all.
- **`enter(name, kind)`** - creates a child of the current scope and makes it current. Names are qualified (`Student.main.for#2`); blocks and for-loops get a running number.
- **`exit()`** - goes back to the enclosing scope. The scope is no longer searched but is kept for the dump.
- **`declare(entry)`** - adds the entry to the current scope and links it to that scope.
- **`lookup(name, kinds)`** - starts in the current scope and moves outward through the parents; returns the first match or `None`. This gives "declared in the current or an enclosing scope", and an inner name shadows an outer one.
- **`dump()`** - returns, for every scope: its name, kind and enclosing scope, then one row per entry (name, kind, type, line, column) and, for methods, the parameter types, return type and modifiers.

### `SemanticErrors`
- **`__init__()`** - empty message list.
- **`report(token, title, detail)`** - records `Semantic Error: <title> at line L, column C. <detail>`. The position is that of the token that triggered the check (identifier, operator, or the first token of the bad expression).

## 5. `Hamza_declarations_checker.py` - `DeclarationChecker`

- **`analyze(program)`** - the entry point: `collect_class` for every class (pass 1), `check_entry_point`, then `check_class` for every class (pass 2).
- **`declare(leaf, kind, data_type, param_types)`** - declares a name in the current scope. It asks `find_clash` first; on a clash it reports `<Kind> '<name>' is already declared in this scope ... First declared at line N.` and does not store the duplicate. Either way it links the leaf to its entry and sets the leaf's type, so the annotated tree stays complete.
- **`find_clash(name, kind, param_types)`** - decides what counts as a duplicate:
  - for parameters and local variables it searches the current block, every enclosing block and the method scope. So a local **may shadow a field** (the class scope is not searched) but **may not redeclare a parameter or another variable of the same method**, including one from an outer block;
  - for classes and fields it searches the current scope for the same kind;
  - for methods it also requires the same parameter types, so overloads with different parameter types are allowed.
- **`collect_class(node)`** - declares the class in the global scope, creates the class scope, stores it on the node, then declares each field and each method signature inside it.
- **`collect_method(node)`** - reads the return type (`void` or a type), the parameter types and the modifiers, declares the method, and stores the entry on the node.
- **`check_entry_point(program)`** - searches every class for a method named `main` that is `public`, `static` and `void`. If none exists: `Missing entry point` at the start of the program.
- **`check_class(node)`** - makes the class scope current, checks each field initializer against the field's type, then checks each method.
- **`check_method(node)`** - enters the method scope, declares the parameters, checks the body (the body shares the method scope, which is why a local cannot reuse a parameter name), then applies the missing-return rule: a non-void method whose body does not return on every path gets `Missing return in method '<name>'`. It then leaves the scope.

## 6. `Abdelrahman_statements_checker.py` - `StatementChecker`

- **`check_statement_list(block)`** - checks each statement of a block.
- **`check_statement(node)`** - dispatches on the node kind:
  - `Block`: enter a block scope, check the statements, exit;
  - `VarDecl`, `AssignStmt`, `ReturnStmt`: the checks below;
  - `ExprStmt`: type-check the call;
  - `IfStmt` / `WhileStmt`: check the condition, then the body (and the `else` branch);
  - `ForStmt`: enter a `for` scope, check init, condition, update and body inside it, exit. The loop variable therefore does not exist after the loop.
- **`check_initializer(declared, expression, subject)`** - computes the expression's type and, if `compatible` fails, reports `Type mismatch ... <subject> is declared as <type>, but a <type> value was provided.` Used for variable initializers, field initializers and assignments.
- **`check_var_decl(node)`** - checks the initializer first and declares the name afterwards, so `int x = x;` reports `x` as undeclared.
- **`check_assign(node)`** - gets the target's declared type (a variable or an array element) and checks the value against it. `float` to `int` is an error; `int` to `float` is fine.
- **`check_condition(expression, keyword)`** - the condition of `if`, `while` and `for` must be `boolean`; otherwise `Invalid condition in '<keyword>' statement ... Expected boolean, but found <type>.`
- **`check_return(node)`**
  - void method with a value: `Unexpected return value`;
  - non-void method with a bare `return;`: `Missing return value`;
  - otherwise the value must be compatible with the return type: `Return type mismatch`.
- **`returns_on_all_paths(node)`** - true if every route through the statement ends in `return`. A `return` counts; a block counts if any statement in it does; an `if` counts only if it has an `else` and both branches do; loops never count because they may run zero times.

## 7. `Seif_expressions_checker.py` - `ExpressionChecker`

- **`expr_type(node)`** - calls `compute_type` and stores the result on the node (`node.type`). This is what produces the types in the annotated tree.
- **`compute_type(node)`** - picks the rule by node kind: NUMBER, STRING, BOOLEAN, IDENTIFIER, `ParenExpr` (the inner type), `UnaryExpr` (minus needs `int` or `float`), `AdditiveExpr` / `MultiplicativeExpr`, `RelationalExpr`, `ArrayAccess`, `MethodCall`.
- **`string_literal_type(lexeme)`** - a single-quoted literal with exactly one character (or one escape) is `char`; every other quoted literal is `String`. Number literals: no dot means `int`, with a dot means `float`; `true` / `false` are `boolean`.
- **`identifier_type(node)`** - looks the name up as a variable, parameter or field. If found, it stores the entry on the node (the semantic link) and returns its type. If not, it reports `Undeclared variable '<name>'` and returns `error`.
- **`arithmetic_type(node)`** - for `+ - * / %`: both operands must be `int` or `float`; the result is `float` if either is `float`, otherwise `int`. **Optional rule implemented:** `+` with a `String` on either side is concatenation and gives `String`. Anything else reports `Invalid operands for '<op>'`.
- **`comparison_type(node)`** - result is `boolean`. `==` and `!=` accept operands that are compatible in either direction; `< > <= >=` need two numbers or two `char`s. Otherwise `Cannot compare <type> with <type>`.
- **`array_access_type(node)`** - the base must be an array type (`int[]`), otherwise `Cannot index '<name>'`; the index must be `int`, otherwise `Invalid array index`; the result is the element type.
- **`method_call_type(node)`** - resolves a call:
  1. For `Class.method(...)` it finds the class in the global scope (`Undeclared class` if missing) and searches that class's methods; for `method(...)` it searches the current class.
  2. It computes the type of every argument first, so errors inside arguments are reported even if the method is unknown.
  3. No method of that name: `Undeclared method '<name>'`.
  4. It takes the first declaration with the same argument count whose parameter types accept the argument types (`int` is accepted for `float`). On success it stores the entry on the node (the semantic link) and returns the return type.
  5. If nothing fits and there are several overloads: `No matching method`. If there is one: `Wrong number of arguments` or `Argument type mismatch` for the first bad parameter. The call still gets the method's return type, so the surrounding expression does not produce extra errors.

## 8. How every rule in the assignment is checked

| Rule | Where | Message starts with |
| --- | --- | --- |
| Declaration before use | `identifier_type` | `Undeclared variable` |
| Scope rules | scopes in `check_statement`, `lookup` | `Undeclared variable` (after the scope ends) |
| Redeclaration | `declare`, `find_clash` | `... is already declared in this scope` |
| Method existence | `method_call_type` | `Undeclared method` |
| Entry point | `check_entry_point` | `Missing entry point` |
| Declaration type consistency | `check_var_decl`, `check_initializer` | `Type mismatch` |
| Assignment compatibility | `check_assign` | `Type mismatch` |
| Operator types | `arithmetic_type`, `comparison_type`, unary in `compute_type` | `Invalid operands` |
| Condition types | `check_condition` | `Invalid condition` |
| Return type consistency | `check_return`, `returns_on_all_paths` | `Return type mismatch`, `Unexpected return value`, `Missing return value`, `Missing return in method` |
| Method call checking | `method_call_type` | `Wrong number of arguments`, `Argument type mismatch`, `No matching method` |
| Array checking | `array_access_type` | `Cannot index`, `Invalid array index` |

## 9. Output

**On errors** (exit code 1) every message is printed in the order found, for example:

```text
Semantic Error: Type mismatch at line 5, column 15. Variable 'age' is declared as int, but a String value was provided.
Semantic Error: Invalid condition in 'if' statement at line 6, column 13. Expected boolean, but found int.
Semantic Error: Undeclared variable 'total' at line 7, column 13.
```

**On success** (exit code 0) `compile_source` prints `Semantic Analysis Successful. Program is valid.`, then `Symbol Table:` (every scope from `dump()`), then `Annotated Parse Tree:`. Each expression and identifier leaf shows its type, and each used identifier and called method shows the entry it links to:

```text
IDENTIFIER 'age' (line 3, col 15)  [type: int, ref: variable age @ A.main, line 3]
```

## 10. Not supported

`&&`, `||`, `!` (Phase 1 has no tokens for them), `new` and class-typed variables. `static` is recorded in the symbol table but not enforced.

## 11. Test files

| File | Purpose |
| --- | --- |
| `inputs/phase3_sample.java` | The assignment sample: exactly 3 semantic errors |
| `inputs/phase3_errors.java` | Every rule broken at least once: 27 errors in one run |
| `inputs/phase3_valid.java` | A valid program: scopes, shadowing, arrays, method calls, two classes |
| `expected_outputs/*.txt` | Saved output of each input |
| `tests/test_semantic.py` | 8 automated tests (`python -m unittest phase3.tests.test_semantic`) |
