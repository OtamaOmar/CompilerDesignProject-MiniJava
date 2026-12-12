# Phase 3 - Seif: expression typing, identifier use, operators, method calls, arrays.
from phase3.Omar_symbol_table import ERROR, NUMERIC, compatible, a_value

VARIABLE_KINDS = ("variable", "parameter", "field")


class ExpressionChecker:
    # Computes an expression's type and stores it on the parse node.
    def expr_type(self, node):
        node.type = self.compute_type(node)  # annotate the parse tree
        return node.type

    # Returns the type of an expression node by kind (literal, identifier, operator, array access, call).
    def compute_type(self, node):
        kind = node.name
        if kind == "NUMBER":
            return "float" if "." in node.token.lexeme else "int"
        if kind == "STRING":
            return self.string_literal_type(node.token.lexeme)
        if kind == "BOOLEAN":
            return "boolean"
        if kind == "IDENTIFIER":
            return self.identifier_type(node)
        if kind == "ParenExpr":
            return self.expr_type(node.children[1])
        if kind == "UnaryExpr":
            operand = self.expr_type(node.children[1])
            if operand in NUMERIC or operand == ERROR:
                return operand
            self.errors.report(node.children[0].token, "Invalid operand for unary '-'",
                               f"Expected int or float, but found {operand}.")
            return ERROR
        if kind in ("AdditiveExpr", "MultiplicativeExpr"):
            return self.arithmetic_type(node)
        if kind == "RelationalExpr":
            return self.comparison_type(node)
        if kind == "ArrayAccess":
            return self.array_access_type(node)
        if kind == "MethodCall":
            return self.method_call_type(node)
        return ERROR

    # Returns 'char' for a one-character single-quoted literal, otherwise 'String'.
    def string_literal_type(self, lexeme):
        body = lexeme[1:-1]
        if lexeme[0] == "'" and (len(body) == 1 or (len(body) == 2 and body[0] == "\\")):
            return "char"
        return "String"

    # Looks up a variable and returns its type; reports it as undeclared if missing.
    def identifier_type(self, node):
        entry = self.table.lookup(node.token.lexeme, VARIABLE_KINDS)
        if entry is None:
            self.errors.report(node.token, f"Undeclared variable '{node.token.lexeme}'")
            return ERROR
        node.symbol = entry
        return entry.type

    # Types + - * / %: numeric operands give int or float; '+' with a String is concatenation.
    def arithmetic_type(self, node):
        left = self.expr_type(node.children[0])
        operator = node.children[1].token
        right = self.expr_type(node.children[2])
        if ERROR in (left, right):
            return ERROR
        if operator.lexeme == "+" and "String" in (left, right):
            return "String"  # optional String concatenation (documented in report)
        if left in NUMERIC and right in NUMERIC:
            return "float" if "float" in (left, right) else "int"
        self.errors.report(operator, f"Invalid operands for '{operator.lexeme}'",
                           f"Expected int or float operands, but found {left} and {right}.")
        return ERROR

    # Types comparison operators: checks the operands are comparable and returns boolean.
    def comparison_type(self, node):
        left = self.expr_type(node.children[0])
        operator = node.children[1].token
        right = self.expr_type(node.children[2])
        if ERROR in (left, right):
            return ERROR
        if operator.lexeme in ("==", "!="):
            ok = compatible(left, right) or compatible(right, left)
        else:  # <, >, <=, >= need an order: numbers, or two chars
            ok = (left in NUMERIC and right in NUMERIC) or left == right == "char"
        if ok:
            return "boolean"
        self.errors.report(operator, f"Invalid operands for '{operator.lexeme}'",
                           f"Cannot compare {left} with {right}.")
        return ERROR

    # Checks the base is an array and the index is int; returns the element type.
    def array_access_type(self, node):
        name = node.children[0]
        base = self.expr_type(name)
        index = self.expr_type(node.children[2])
        result = ERROR
        if base != ERROR:
            if base.endswith("[]"):
                result = base[:-2]
            else:
                self.errors.report(name.token, f"Cannot index '{name.token.lexeme}'",
                                   f"Indexing needs an array, but it is {base}.")
        if index not in ("int", ERROR):
            self.errors.report(node.children[2].first_token(), "Invalid array index",
                               f"Expected int, but found {index}.")
        return result

    # Resolves a method call, checks argument count and types, and returns the method's return type.
    def method_call_type(self, node):
        if node.children[1].name == "DOT":  # ClassName.method(...)
            class_leaf, name_leaf = node.children[0], node.children[2]
            classes = self.table.global_scope.find(class_leaf.token.lexeme, ("class",))
            if not classes:
                self.errors.report(class_leaf.token,
                                   f"Undeclared class '{class_leaf.token.lexeme}'")
                scope = None
            else:
                class_leaf.symbol = classes[0]
                class_leaf.type = "class"
                scope = classes[0].members
        else:
            name_leaf, scope = node.children[0], self.current_class
        arguments = [a for a in node.children[-2].children if a.name != "COMMA"]
        arg_types = [self.expr_type(a) for a in arguments]
        if scope is None:
            return ERROR

        name = name_leaf.token.lexeme
        candidates = scope.find(name, ("method",))
        if not candidates:
            self.errors.report(name_leaf.token, f"Undeclared method '{name}'")
            return ERROR
        for method in candidates:
            if len(method.param_types) == len(arg_types) and all(
                    compatible(p, a) for p, a in zip(method.param_types, arg_types)):
                name_leaf.symbol = node.symbol = method
                name_leaf.type = method.return_type
                return method.return_type

        if len(candidates) > 1:
            self.errors.report(name_leaf.token, f"No matching method '{name}'",
                               f"No declared version accepts ({', '.join(arg_types)}).")
            return ERROR
        method = candidates[0]
        if len(method.param_types) != len(arg_types):
            self.errors.report(name_leaf.token, f"Wrong number of arguments for '{name}'",
                               f"Expected {len(method.param_types)}, "
                               f"but found {len(arg_types)}.")
        else:
            for i, (p, a) in enumerate(zip(method.param_types, arg_types)):
                if not compatible(p, a):
                    self.errors.report(arguments[i].first_token(),
                                       f"Argument type mismatch in call to '{name}'",
                                       f"Parameter {i + 1} expects {p}, but "
                                       f"{a_value(a)} was provided.")
                    break
        return method.return_type  # still typed, so callers do not cascade
