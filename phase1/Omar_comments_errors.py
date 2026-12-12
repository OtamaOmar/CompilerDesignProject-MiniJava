from phase1.Omar_token_model import display_lexeme

class LexicalError:
    # Stores one lexical error: message, offending text and position.
    def __init__(self, message, lexeme, line, column):
        self.message = message
        self.lexeme = lexeme
        self.line = line
        self.column = column

    # Formats the error as 'Error: <message> '<lexeme>' at line L, column C.'.
    def format(self):
        lexeme = display_lexeme(self.lexeme)
        return (
            f"Error: {self.message} '{lexeme}' "
            f"at line {self.line}, column {self.column}."
        )

class ErrorReporter:
    # Starts with an empty error list.
    def __init__(self):
        self.errors = []

    # Creates a LexicalError, records it and returns it.
    def report(self, message, lexeme, line, column):
        error = LexicalError(message, lexeme, line, column)
        self.errors.append(error)
        return error

class CommentRecognizer:
    # Keeps the error reporter used for unclosed comments.
    def __init__(self, errors):
        self.errors = errors

    # Skips a // or /* */ comment; returns (handled, error), where error is set for an unclosed comment.
    def try_skip(self, cursor):
        if cursor.peek() != "/":
            return False, None

        if cursor.peek(1) == "/":
            cursor.advance()
            cursor.advance()
            while not cursor.at_end() and cursor.peek() != "\n":
                cursor.advance()
            return True, None

        if cursor.peek(1) == "*":
            start = cursor.index
            line = cursor.line
            column = cursor.column
            cursor.advance()
            cursor.advance()

            while not cursor.at_end():
                if cursor.peek() == "*" and cursor.peek(1) == "/":
                    cursor.advance()
                    cursor.advance()
                    return True, None
                cursor.advance()

            lexeme = cursor.source[start:cursor.index]
            error = self.errors.report("Unclosed comment", lexeme, line, column)
            return True, error

        return False, None