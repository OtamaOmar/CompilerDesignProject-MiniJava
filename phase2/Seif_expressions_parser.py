# Phase 2 - Seif: expressions with precedence, calls, array access, arguments.
# Precedence (low to high), all left-associative, iteration instead of left recursion:
#   Expression     -> Additive { LOGOP Additive }
#   Additive       -> Multiplicative { ('+' | '-') Multiplicative }
#   Multiplicative -> Unary { ('*' | '/' | '%') Unary }
#   Unary          -> '-' Unary | Primary
#   Primary        -> NUMBER | STRING | BOOLEAN | LPAR Expression RPAR | NameExpr
#   NameExpr       -> IDENTIFIER
#                   | IDENTIFIER [ DOT IDENTIFIER ] LPAR ArgList RPAR   (MethodCall)
#                   | IDENTIFIER LSQU Expression RSQU                    (ArrayAccess)
#   ArgList        -> [ Expression { COMMA Expression } ]
# A level with no operator returns its operand directly, so the tree is not padded
# with single-child chains.
from phase2.Omar_parser_core import ParseNode


class ExpressionParser:
    # Parses comparisons (lowest precedence), left-associative.
    def parse_expression(self):
        left = self.parse_additive()
        while self.check("LOGOP"):
            left = ParseNode("RelationalExpr", [left, self.leaf(), self.parse_additive()])
        return left

    # True if the current token is a MATHOP whose lexeme is in `operators`.
    def is_mathop(self, operators):
        return self.check("MATHOP") and self.peek().lexeme in operators

    # Parses '+' and '-' chains, left-associative.
    def parse_additive(self):
        left = self.parse_multiplicative()
        while self.is_mathop(("+", "-")):
            left = ParseNode("AdditiveExpr", [left, self.leaf(), self.parse_multiplicative()])
        return left

    # Parses '*', '/' and '%' chains, left-associative.
    def parse_multiplicative(self):
        left = self.parse_unary()
        while self.is_mathop(("*", "/", "%")):
            left = ParseNode("MultiplicativeExpr", [left, self.leaf(), self.parse_unary()])
        return left

    # Parses an optional unary minus followed by a primary expression.
    def parse_unary(self):
        if self.is_mathop(("-",)):
            return ParseNode("UnaryExpr", [self.leaf(), self.parse_unary()])
        return self.parse_primary()

    # Parses a literal, a parenthesized expression or a name-based expression.
    def parse_primary(self):
        if self.check("NUMBER", "STRING", "BOOLEAN"):
            return self.leaf()
        if self.check("LPAR"):
            return ParseNode("ParenExpr", [self.leaf(), self.parse_expression(),
                                           self.expect("RPAR", "')'")])
        if self.check("IDENTIFIER"):
            return self.parse_name()
        self.error("an expression")

    # Parses an identifier and decides whether it is a plain variable, a method call or an array access.
    def parse_name(self):
        name = self.leaf()
        if self.check("DOT"):
            node = ParseNode("MethodCall", [name, self.leaf(),
                                            self.expect("IDENTIFIER", "method name")])
            node.add(self.expect("LPAR", "'('"))
            return self.parse_call_rest(node)
        if self.check("LPAR"):
            return self.parse_call_rest(ParseNode("MethodCall", [name, self.leaf()]))
        if self.check("LSQU"):
            return ParseNode("ArrayAccess", [name, self.leaf(), self.parse_expression(),
                                             self.expect("RSQU", "']'")])
        return name

    # Parses 'arguments )' after the '(' of a method call.
    def parse_call_rest(self, node):
        node.add(self.parse_arg_list())
        node.add(self.expect("RPAR", "')'"))
        return node

    # Parses zero or more comma-separated argument expressions.
    def parse_arg_list(self):
        node = ParseNode("ArgList")
        if self.check("RPAR"):
            return node
        node.add(self.parse_expression())
        while self.check("COMMA"):
            node.add(self.leaf())
            node.add(self.parse_expression())
        return node
