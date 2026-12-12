from phase1.Omar_token_model import Token

class SymbolEntry:
    # Stores one identifier: its name and where it first appeared.
    def __init__(self, lexeme, line, column):
        self.lexeme = lexeme
        self.tokenType = "IDENTIFIER"
        self.line = line
        self.column = column

class SymbolTable:
    # Starts an empty identifier table.
    def __init__(self):
        self.entries = []

    # Adds an identifier on first sight; returns the existing entry if the name is already stored.
    def add(self, lexeme, line, column):
        for entry in self.entries:
            if entry.lexeme == lexeme:
                return entry

        entry = SymbolEntry(lexeme, line, column)
        self.entries.append(entry)
        return entry

class NameRecognizer:
    # Keeps the symbol table and defines the keyword-to-token-type map.
    def __init__(self, symbol_table):
        self.symbol_table = symbol_table
        self.keywords = {
            "class": "CLASS",
            "public": "PUBLIC",
            "static": "STATIC",
            "void": "VOID",
            "int": "INT",
            "float": "FLOAT",
            "boolean": "BOOLEAN",
            "char": "CHAR",
            "String": "STRING_TYPE",
            "if": "IF",
            "else": "ELSE",
            "while": "WHILE",
            "for": "FOR",
            "return": "RETURN",
            "main": "MAIN",
        }

    # True for an ASCII letter (a-z, A-Z).
    def is_letter(self, character):
        return ("a" <= character <= "z") or ("A" <= character <= "Z")

    # True for a decimal digit (0-9).
    def is_digit(self, character):
        return "0" <= character <= "9"

    # True if the character may start an identifier (letter or underscore).
    def is_identifier_start(self, character):
        return self.is_letter(character) or character == "_"

    # True if the character may continue an identifier (letter, digit or underscore).
    def is_identifier_part(self, character):
        return self.is_identifier_start(character) or self.is_digit(character)

    # Reads a word and returns a BOOLEAN, keyword or IDENTIFIER token (identifiers also go into the symbol table).
    def read_word(self, cursor, literal_recognizer):
        line = cursor.line
        column = cursor.column
        lexeme = ""

        while self.is_identifier_part(cursor.peek()):
            lexeme = lexeme + cursor.advance()

        # Abdelrahman Part
        boolean_token = literal_recognizer.boolean_token(lexeme, line, column)
        if boolean_token is not None:
            return boolean_token

        if lexeme in self.keywords:
            return Token(lexeme, self.keywords[lexeme], line, column)

        self.symbol_table.add(lexeme, line, column)
        return Token(lexeme, "IDENTIFIER", line, column)

    # Finishes reading a word that started with a digit and reports it as an invalid identifier.
    def read_invalid_identifier(self, cursor, prefix, line, column, errors):
        lexeme = prefix
        while self.is_identifier_part(cursor.peek()):
            lexeme = lexeme + cursor.advance()

        return errors.report("Invalid identifier", lexeme, line, column)