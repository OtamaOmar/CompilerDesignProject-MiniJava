from phase1.Omar_token_model import Token
from phase1.Seif_names import NameRecognizer, SymbolTable
from phase1.Abdelrahman_literals import LiteralRecognizer
from phase1.Omar_comments_errors import CommentRecognizer, ErrorReporter

class CharacterCursor:
    # Normalizes line endings to \n and starts at index 0, line 1, column 1.
    def __init__(self, source):
        self.source = source.replace("\r\n", "\n").replace("\r", "\n")
        self.index = 0
        self.line = 1
        self.column = 1

    # True when every character has been consumed.
    def at_end(self):
        return self.index >= len(self.source)

    # Returns the character `offset` positions ahead without consuming it ('' past the end).
    def peek(self, offset=0):
        position = self.index + offset
        if position >= len(self.source):
            return ""
        return self.source[position]

    # Consumes and returns one character, updating the line and column counters.
    def advance(self):
        if self.at_end():
            return ""

        character = self.source[self.index]
        self.index = self.index + 1
        if character == "\n":
            self.line = self.line + 1
            self.column = 1
        else:
            self.column = self.column + 1
        return character

class Lexer:
    # Creates the cursor, symbol table, error reporter and the recognizers used by the scan loop.
    def __init__(self, source):
        self.cursor = CharacterCursor(source)
        self.symbol_table = SymbolTable()
        self.errors = ErrorReporter()
        self.names = NameRecognizer(self.symbol_table)
        self.literals = LiteralRecognizer(self.errors)
        self.comments = CommentRecognizer(self.errors)
        self.tokens = []
        self.events = []

    # Main loop: skips whitespace and comments, then reads strings, numbers, words, operators or reports invalid characters; returns the token list.
    def scan(self):
        while not self.cursor.at_end():
            character = self.cursor.peek()

            if character in " \t\n\v\f":
                self.cursor.advance()
                continue

            if character == "/":
                handled, error = self.comments.try_skip(self.cursor)
                if handled:
                    if error is not None:
                        self.events.append(error)
                    continue

            if character == '"' or character == "'":
                item = self.literals.read_string(self.cursor)
            elif self.names.is_digit(character):
                item = self.literals.read_number(self.cursor, self.names)
            elif self.names.is_identifier_start(character):
                item = self.names.read_word(self.cursor, self.literals)
            else:
                item = self.literals.read_operator_or_delimiter(self.cursor)
                if item is None:
                    line = self.cursor.line
                    column = self.cursor.column
                    bad_character = self.cursor.advance()
                    item = self.errors.report(
                        "Invalid character", bad_character, line, column
                    )

            self.events.append(item)
            if isinstance(item, Token):
                self.tokens.append(item)

        return self.tokens