from phase1.Omar_token_model import Token, display_lexeme


# Prints every token and lexical error in scan order, then the identifier symbol table.
def print_results(lexer):
    for item in lexer.events:
        if isinstance(item, Token):
            print(f"Lexeme: {display_lexeme(item.lexeme)}, Token: {item.tokenType}")
        else:
            print(item.format())

    print("\nSymbol Table:")
    if not lexer.symbol_table.entries:
        print("(empty)")

    for entry in lexer.symbol_table.entries:
        print(
            f"Lexeme: {entry.lexeme}, Token: {entry.tokenType}, "
            f"First line: {entry.line}, First column: {entry.column}"
        )
