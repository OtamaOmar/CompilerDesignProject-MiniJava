class Token:
    # Stores one token: its text, type and start position (line, column).
    def __init__(self, lexeme, token_type, line, column):
        self.lexeme = lexeme
        self.tokenType = token_type
        self.line = line
        self.column = column


# Makes control characters (newline, tab, carriage return) visible for printing.
def display_lexeme(lexeme):
    return lexeme.replace("\r", "\\r").replace("\n", "\\n").replace("\t", "\\t")