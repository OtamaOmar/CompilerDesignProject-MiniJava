# Phase 2 - Abdelrahman: blocks and every statement form.
from phase2.Omar_parser_core import ParseNode, ParseFailure, TYPE_TOKENS

STATEMENT_SYNC = ("IF", "WHILE", "FOR", "RETURN", "LCUR", "RCUR") + TYPE_TOKENS


class StatementParser:
    # Block -> LCUR StmtList RCUR ;  StmtList -> { Statement }
    # Parses '{ statements }'; recovers from a bad statement and keeps going.
    def parse_block(self):
        node = ParseNode("Block", [self.expect("LCUR", "'{'")])
        statements = node.add(ParseNode("StmtList"))
        while not self.check("RCUR", "EOF"):
            start = self.pos
            try:
                statements.add(self.parse_statement())
            except ParseFailure:
                self.synchronize(STATEMENT_SYNC, start)
        node.add(self.expect("RCUR", "'}'"))
        return node

    # Statement -> Block | IfStmt | WhileStmt | ForStmt
    #            | ReturnStmt SEMICOLON | SimpleStmt SEMICOLON
    # Chooses the statement form from the first token: block, if, while, for, return, or a simple statement ending in ';'.
    def parse_statement(self):
        if self.check("LCUR"):
            return self.parse_block()
        if self.check("IF"):
            return self.parse_if()
        if self.check("WHILE"):
            return self.parse_while()
        if self.check("FOR"):
            return self.parse_for()
        if self.check("RETURN"):
            return self.parse_return()
        node = self.parse_simple_statement(allow_declaration=True)
        node.add(self.expect("SEMICOLON", "';'"))
        return node

    # SimpleStmt -> VarDecl | AssignStmt | ExprStmt
    # AssignStmt -> (IDENTIFIER | ArrayAccess) ASSIGN Expression
    # ExprStmt   -> MethodCall
    # Parses a variable declaration, an assignment or a method-call statement (without the ';').
    def parse_simple_statement(self, allow_declaration):
        if self.check(*TYPE_TOKENS):
            if not allow_declaration:
                self.error("an assignment or method call")
            return self.parse_var_decl()

        target = self.parse_expression()
        if self.check("ASSIGN"):
            if target.name not in ("IDENTIFIER", "ArrayAccess"):
                self.error("a variable before '='", target.first_token())
            return ParseNode("AssignStmt", [target, self.leaf(), self.parse_expression()])
        if target.name == "MethodCall":
            return ParseNode("ExprStmt", [target])
        self.error("'='")

    # VarDecl -> Type IDENTIFIER [ ASSIGN Expression ]
    # Parses 'Type name [= expression]'.
    def parse_var_decl(self):
        type_node = self.parse_type()
        node = ParseNode("VarDecl", [type_node,
                                     self.expect("IDENTIFIER", "variable name")])
        if self.check("ASSIGN"):
            node.add(self.leaf())
            node.add(self.parse_expression())
        return node

    # Parses a condition expression and rejects an empty one such as 'if ()'.
    def parse_condition(self):
        if self.check("RPAR", "SEMICOLON"):
            self.error("a condition")
        return self.parse_expression()

    # IfStmt -> IF LPAR Expression RPAR Statement [ ELSE Statement ]
    # Dangling else: the inner parse_if grabs the ELSE first, so it binds to the nearest IF.
    # Parses 'if (cond) stmt [else stmt]'; an else binds to the nearest if.
    def parse_if(self):
        node = ParseNode("IfStmt", [self.leaf(), self.expect("LPAR", "'('")])
        node.add(self.parse_condition())
        node.add(self.expect("RPAR", "')'"))
        node.add(self.parse_statement())
        if self.check("ELSE"):
            node.add(self.leaf())
            node.add(self.parse_statement())
        return node

    # WhileStmt -> WHILE LPAR Expression RPAR Statement
    # Parses 'while (cond) stmt'.
    def parse_while(self):
        node = ParseNode("WhileStmt", [self.leaf(), self.expect("LPAR", "'('")])
        node.add(self.parse_condition())
        node.add(self.expect("RPAR", "')'"))
        node.add(self.parse_statement())
        return node

    # ForStmt -> FOR LPAR ForInit SEMICOLON Expression SEMICOLON ForUpdate RPAR Statement
    # ForInit -> [ VarDecl | AssignStmt ] ;  ForUpdate -> [ AssignStmt | ExprStmt ]
    # Parses 'for (init; cond; update) stmt'.
    def parse_for(self):
        node = ParseNode("ForStmt", [self.leaf(), self.expect("LPAR", "'('")])
        init = node.add(ParseNode("ForInit"))
        if not self.check("SEMICOLON"):
            init.add(self.parse_simple_statement(allow_declaration=True))
        node.add(self.expect("SEMICOLON", "';'"))
        node.add(self.parse_condition())
        node.add(self.expect("SEMICOLON", "';'"))
        update = node.add(ParseNode("ForUpdate"))
        if not self.check("RPAR"):
            update.add(self.parse_simple_statement(allow_declaration=False))
        node.add(self.expect("RPAR", "')'"))
        node.add(self.parse_statement())
        return node

    # ReturnStmt -> RETURN [ Expression ] SEMICOLON
    # Parses 'return [expression];'.
    def parse_return(self):
        node = ParseNode("ReturnStmt", [self.leaf()])
        if not self.check("SEMICOLON"):
            node.add(self.parse_expression())
        node.add(self.expect("SEMICOLON", "';'"))
        return node
