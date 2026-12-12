from phase1.Omar_token_model import Token

class LiteralRecognizer:
    # Keeps the error reporter and defines the operator and delimiter token tables.
    def __init__(self, errors):
        self.errors = errors
        self.two_character_operators = {
            "<=": "LOGOP",
            ">=": "LOGOP",
            "==": "LOGOP",
            "!=": "LOGOP",
        }
        self.one_character_tokens = {
            "=": "ASSIGN",
            "+": "MATHOP",
            "-": "MATHOP",
            "*": "MATHOP",
            "/": "MATHOP",
            "%": "MATHOP",
            "<": "LOGOP",
            ">": "LOGOP",
            "(": "LPAR",
            ")": "RPAR",
            "{": "LCUR",
            "}": "RCUR",
            "[": "LSQU",
            "]": "RSQU",
            ";": "SEMICOLON",
            ",": "COMMA",
            ".": "DOT",
        }

    # Returns a BOOLEAN token for 'true' or 'false', otherwise None.
    def boolean_token(self, lexeme, line, column):
        if lexeme == "true" or lexeme == "false":
            return Token(lexeme, "BOOLEAN", line, column)
        return None

    # Reads an integer or decimal NUMBER; reports invalid identifiers like 1name and invalid numbers like 1.2.3.
    def read_number(self, cursor, names):
        line = cursor.line
        column = cursor.column
        lexeme = ""

        while names.is_digit(cursor.peek()):
            lexeme = lexeme + cursor.advance()

        if cursor.peek() == "." and cursor.peek(1) == ".":
            return self.read_invalid_number(cursor, names, lexeme, line, column)

        if cursor.peek() == "." and names.is_digit(cursor.peek(1)):
            lexeme = lexeme + cursor.advance()
            while names.is_digit(cursor.peek()):
                lexeme = lexeme + cursor.advance()

            if cursor.peek() == "." or names.is_identifier_start(cursor.peek()):
                return self.read_invalid_number(cursor, names, lexeme, line, column)

        if names.is_identifier_start(cursor.peek()):
            return names.read_invalid_identifier(
                cursor, lexeme, line, column, self.errors
            )

        return Token(lexeme, "NUMBER", line, column)

    # Consumes the rest of a malformed number and reports it as an error.
    def read_invalid_number(self, cursor, names, prefix, line, column):
        lexeme = prefix
        while names.is_identifier_part(cursor.peek()) or cursor.peek() == ".":
            lexeme = lexeme + cursor.advance()
        return self.errors.report("Invalid number", lexeme, line, column)

    # Reads a single- or double-quoted STRING (handling backslash escapes); reports an unclosed string at end of line.
    def read_string(self, cursor):
        line = cursor.line
        column = cursor.column
        quote = cursor.advance()
        lexeme = quote

        while not cursor.at_end() and cursor.peek() != "\n":
            character = cursor.advance()
            lexeme = lexeme + character

            if character == quote:
                return Token(lexeme, "STRING", line, column)

            if character == "\\":
                if cursor.at_end() or cursor.peek() == "\n":
                    break
                lexeme = lexeme + cursor.advance()

        return self.errors.report("Unclosed string", lexeme, line, column)

    # Reads a two- or one-character operator or delimiter token; returns None if the character is not one.
    def read_operator_or_delimiter(self, cursor):
        line = cursor.line
        column = cursor.column
        pair = cursor.peek() + cursor.peek(1)

        if pair in self.two_character_operators:
            cursor.advance()
            cursor.advance()
            return Token(pair, self.two_character_operators[pair], line, column)

        character = cursor.peek()
        if character in self.one_character_tokens:
            cursor.advance()
            return Token(character, self.one_character_tokens[character], line, column)

        return None