# Phase 2 - Hamza: Program, classes, fields, methods, modifiers, types, parameters.
from phase2.Omar_parser_core import ParseNode, ParseFailure, TYPE_TOKENS

MEMBER_SYNC = ("PUBLIC", "STATIC", "VOID", "RCUR") + TYPE_TOKENS


class DeclarationParser:
    # Program -> ClassDecl { ClassDecl }
    # Parses one or more classes; after a failed class, skips ahead to the next 'class' keyword.
    def parse_program(self):
        program = ParseNode("Program")
        if self.check("EOF"):
            try:
                self.error("'class'")
            except ParseFailure:
                pass
        while not self.check("EOF"):
            start = self.pos
            try:
                program.add(self.parse_class())
            except ParseFailure:
                if self.pos == start:
                    self.advance()
                while not self.check("EOF", "CLASS"):
                    self.advance()
        return program

    # ClassDecl -> CLASS IDENTIFIER LCUR MemberList RCUR
    # Parses 'class Name { members }'.
    def parse_class(self):
        node = ParseNode("ClassDecl")
        node.add(self.expect("CLASS", "'class'"))
        node.add(self.expect("IDENTIFIER", "class name"))
        node.add(self.expect("LCUR", "'{'"))
        node.add(self.parse_member_list())
        node.add(self.expect("RCUR", "'}'"))
        return node

    # MemberList -> { Member }
    # Parses members until '}'; recovers from a bad member and keeps going.
    def parse_member_list(self):
        node = ParseNode("MemberList")
        while not self.check("RCUR", "EOF", "CLASS"):
            start = self.pos
            try:
                node.add(self.parse_member())
            except ParseFailure:
                self.synchronize(MEMBER_SYNC, start)
        return node

    # Member -> FieldDecl | MethodDecl  (decided after Modifiers ReturnType IDENTIFIER)
    # Parses modifiers and a type, then decides between a field and a method by looking for '('.
    def parse_member(self):
        modifiers = self.parse_modifiers()
        if self.check("VOID"):
            return_type = ParseNode("ReturnType", [self.leaf()])
            name = self.parse_method_name()
            return self.parse_method_rest(modifiers, return_type, name)

        type_node = self.parse_type()
        name = self.leaf() if self.check("MAIN") else self.expect(
            "IDENTIFIER", "field or method name")
        if name.name == "MAIN" and not self.check("LPAR"):
            self.error("'('")  # 'main' can only name a method
        if self.check("LPAR"):
            return self.parse_method_rest(
                modifiers, ParseNode("ReturnType", [type_node]), name)

        # FieldDecl -> Modifiers Type IDENTIFIER [ ASSIGN Expression ] SEMICOLON
        node = ParseNode("FieldDecl", [modifiers, type_node, name])
        if self.check("ASSIGN"):
            node.add(self.leaf())
            node.add(self.parse_expression())
        node.add(self.expect("SEMICOLON", "';'"))
        return node

    # Reads a method name: IDENTIFIER or the MAIN token.
    def parse_method_name(self):
        if self.check("MAIN"):
            return self.leaf()
        return self.expect("IDENTIFIER", "method name")

    # MethodDecl -> Modifiers ReturnType MethodName LPAR ParamList RPAR Block
    # MethodName -> IDENTIFIER | MAIN
    # Parses '( params ) { body }' for a method whose header was already read.
    def parse_method_rest(self, modifiers, return_type, name):
        node = ParseNode("MethodDecl", [modifiers, return_type,
                                        ParseNode("MethodName", [name])])
        node.add(self.expect("LPAR", "'('"))
        node.add(self.parse_param_list())
        node.add(self.expect("RPAR", "')'"))
        node.add(self.parse_block())
        return node

    # Modifiers -> { PUBLIC | STATIC }
    # Parses any number of 'public' / 'static' keywords.
    def parse_modifiers(self):
        node = ParseNode("Modifiers")
        while self.check("PUBLIC", "STATIC"):
            node.add(self.leaf())
        return node

    # Type -> (INT | FLOAT | BOOLEAN | CHAR | STRING_TYPE) [ LSQU RSQU ]
    # Parses a type keyword with an optional '[]' array suffix.
    def parse_type(self):
        if not self.check(*TYPE_TOKENS):
            self.error("a type")
        node = ParseNode("Type", [self.leaf()])
        if self.check("LSQU"):
            node.add(self.leaf())
            node.add(self.expect("RSQU", "']'"))
        return node

    # ParamList -> [ Param { COMMA Param } ]
    # Parses zero or more comma-separated parameters.
    def parse_param_list(self):
        node = ParseNode("ParamList")
        if self.check("RPAR"):
            return node
        node.add(self.parse_param())
        while self.check("COMMA"):
            node.add(self.leaf())
            node.add(self.parse_param())
        return node

    # Param -> Type IDENTIFIER
    # Parses one parameter: a type followed by a name.
    def parse_param(self):
        type_node = self.parse_type()
        return ParseNode("Param", [type_node,
                                   self.expect("IDENTIFIER", "parameter name")])
