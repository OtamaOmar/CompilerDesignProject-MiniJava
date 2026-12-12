# Phase 3 - Abdelrahman: statements, block/for scopes, assignments, conditions, returns.
from phase3.Omar_symbol_table import ERROR, compatible, type_name, a_value


class StatementChecker:
    # Checks each statement inside a block.
    def check_statement_list(self, block):
        for statement in block.children[1].children:
            self.check_statement(statement)

    # Dispatches on the statement kind and opens/closes block and for scopes.
    def check_statement(self, node):
        kind = node.name
        if kind == "Block":
            self.table.enter("block", "block")
            self.check_statement_list(node)
            self.table.exit()
        elif kind == "VarDecl":
            self.check_var_decl(node)
        elif kind == "AssignStmt":
            self.check_assign(node)
        elif kind == "ExprStmt":
            self.expr_type(node.children[0])
        elif kind == "ReturnStmt":
            self.check_return(node)
        elif kind == "IfStmt":
            self.check_condition(node.children[2], "if")
            self.check_statement(node.children[4])
            if len(node.children) > 6:
                self.check_statement(node.children[6])
        elif kind == "WhileStmt":
            self.check_condition(node.children[2], "while")
            self.check_statement(node.children[4])
        elif kind == "ForStmt":
            # The init variable lives in its own scope, so it is gone after the loop.
            self.table.enter("for", "block")
            for init in node.children[2].children:
                self.check_statement(init)
            self.check_condition(node.children[4], "for")
            for update in node.children[6].children:
                self.check_statement(update)
            self.check_statement(node.children[8])
            self.table.exit()

    # Reports a type mismatch when the value's type is not compatible with the declared type.
    def check_initializer(self, declared, expression, subject):
        found = self.expr_type(expression)
        if not compatible(declared, found):
            self.errors.report(
                expression.first_token(), "Type mismatch",
                f"{subject} is declared as {declared}, but {a_value(found)} was provided.")

    # Checks the initializer (before the name exists) and then declares the variable.
    def check_var_decl(self, node):
        declared = type_name(node.children[0])
        name = node.children[1]
        if len(node.children) > 3 and node.children[2].name == "ASSIGN":
            # Checked before declaring, so 'int x = x;' reports x as undeclared.
            self.check_initializer(declared, node.children[3],
                                   f"Variable '{name.token.lexeme}'")
        self.declare(name, "variable", declared)

    # Checks that the assigned value is compatible with the target's declared type.
    def check_assign(self, node):
        target, value = node.children[0], node.children[2]
        declared = self.expr_type(target)
        name = target.first_token().lexeme
        subject = f"Variable '{name}'" if target.name == "IDENTIFIER" \
            else f"Element of array '{name}'"
        self.check_initializer(declared, value, subject)

    # Reports an error unless an if/while/for condition is boolean.
    def check_condition(self, expression, keyword):
        found = self.expr_type(expression)
        if found not in ("boolean", ERROR):
            self.errors.report(
                expression.first_token(), f"Invalid condition in '{keyword}' statement",
                f"Expected boolean, but found {found}.")

    # Checks the return statement against the method's return type (void rules included).
    def check_return(self, node):
        method = self.current_method
        has_value = len(node.children) > 2
        if method.return_type == "void":
            if has_value:
                self.expr_type(node.children[1])
                self.errors.report(
                    node.children[1].first_token(), "Unexpected return value",
                    f"Method '{method.name}' is void and must not return a value.")
        elif not has_value:
            self.errors.report(
                node.first_token(), "Missing return value",
                f"Method '{method.name}' must return {method.return_type}.")
        else:
            value = node.children[1]
            found = self.expr_type(value)
            if not compatible(method.return_type, found):
                self.errors.report(
                    value.first_token(), "Return type mismatch",
                    f"Method '{method.name}' returns {method.return_type}, "
                    f"but {a_value(found)} was provided.")

    # True if every execution path of the statement ends in a return (loops never count).
    def returns_on_all_paths(self, node):
        if node.name == "ReturnStmt":
            return True
        if node.name == "Block":
            return any(self.returns_on_all_paths(s) for s in node.children[1].children)
        if node.name == "IfStmt" and len(node.children) > 6:
            return (self.returns_on_all_paths(node.children[4])
                    and self.returns_on_all_paths(node.children[6]))
        return False  # loops may run zero times
