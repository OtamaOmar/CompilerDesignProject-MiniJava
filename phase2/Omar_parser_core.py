# Phase 2 - Omar: parse tree nodes, token stream, syntax errors, panic-mode recovery.
from phase1.Omar_token_model import Token, display_lexeme

TYPE_TOKENS = ("INT", "FLOAT", "BOOLEAN", "CHAR", "STRING_TYPE")


class ParseFailure(Exception):
    """Raised after a syntax error is recorded; caught by a recovery point."""


class ParseNode:
    # Creates a tree node with a name, children, an optional token and empty Phase 3 fields (type, symbol).
    def __init__(self, name, children=None, token=None):
        self.name = name
        self.children = children if children is not None else []
        self.token = token
        self.type = None    # Phase 3: inferred / verified data type
        self.symbol = None  # Phase 3: link to the SymbolEntry used here

    # Appends a child node and returns it.
    def add(self, child):
        self.children.append(child)
        return child

    # Returns the first token under this node (used for error positions), or None.
    def first_token(self):
        if self.token is not None:
            return self.token
        for child in self.children:
            token = child.first_token()
            if token is not None:
                return token
        return None

    # Builds the printed line for this node: name, token position and any Phase 3 annotations.
    def label(self):
        if self.token is None:
            text = self.name
        else:
            text = (f"{self.name} '{display_lexeme(self.token.lexeme)}' "
                    f"(line {self.token.line}, col {self.token.column})")
        notes = []
        if self.type is not None:
            notes.append(f"type: {self.type}")
        if self.symbol is not None:
            notes.append(f"ref: {self.symbol.describe()}")
        if notes:
            text = text + "  [" + ", ".join(notes) + "]"
        return text

    # Returns this subtree as indented text lines.
    def render(self, depth=0):
        lines = ["  " * depth + self.label()]
        for child in self.children:
            lines.extend(child.render(depth + 1))
        return lines


class SyntaxErrorInfo:
    # Stores one syntax error: message and position.
    def __init__(self, message, line, column):
        self.message = message
        self.line = line
        self.column = column

    # Formats the error as 'Syntax Error: <message>'.
    def format(self):
        return f"Syntax Error: {self.message}"


class ParserCore:
    # Copies the token list, appends an EOF token and resets the position and error list.
    def __init__(self, tokens):
        self.tokens = list(tokens)
        if self.tokens:
            last = self.tokens[-1]
            end_line, end_column = last.line, last.column + len(last.lexeme)
        else:
            end_line, end_column = 1, 1
        self.tokens.append(Token("<EOF>", "EOF", end_line, end_column))
        self.pos = 0
        self.errors = []

    # Returns the token `offset` ahead without consuming it (EOF past the end).
    def peek(self, offset=0):
        return self.tokens[min(self.pos + offset, len(self.tokens) - 1)]

    # True if the current token has one of the given types.
    def check(self, *token_types):
        return self.peek().tokenType in token_types

    # Consumes and returns the current token (never moves past EOF).
    def advance(self):
        token = self.peek()
        if token.tokenType != "EOF":
            self.pos = self.pos + 1
        return token

    # Consumes the current token and wraps it in a leaf ParseNode.
    def leaf(self):
        token = self.advance()
        return ParseNode(token.tokenType, token=token)

    # Consumes a token of the given type as a leaf, or records a syntax error and raises ParseFailure.
    def expect(self, token_type, description):
        if self.check(token_type):
            return self.leaf()
        self.error(description)

    # Records 'Expected X ... but found Y' at the token's position and raises ParseFailure.
    def error(self, expected, token=None):
        token = token or self.peek()
        if token.tokenType == "EOF":
            found = "end of file"
        else:
            found = f"'{display_lexeme(token.lexeme)}'"
        self.errors.append(SyntaxErrorInfo(
            f"Expected {expected} at line {token.line}, column {token.column}, "
            f"but found {found}.",
            token.line, token.column,
        ))
        raise ParseFailure()

    def synchronize(self, stop_types, start_pos):
        """Panic mode: skip to ';' (consumed) or to a token in stop_types (kept)."""
        if self.pos == start_pos:
            self.advance()  # guarantee progress so recovery cannot loop forever
        while not self.check("EOF"):
            if self.check("SEMICOLON"):
                self.advance()
                return
            if self.check(*stop_types):
                return
            self.advance()
