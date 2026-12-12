# Phase 3 - Hamza: declarations, redeclaration, entry point, class/method scopes.
from phase3.Omar_symbol_table import SymbolEntry, type_name

LOCAL_KINDS = ("parameter", "variable")


class DeclarationChecker:
    # Runs the analysis: collect declarations, check the entry point, then check bodies.
    def analyze(self, program):
        # Pass 1 collects every class, field and method signature so a method may
        # call another method (or class) declared later in the file.
        for class_node in program.children:
            self.collect_class(class_node)
        self.check_entry_point(program)
        # Pass 2 checks field initializers and method bodies.
        for class_node in program.children:
            self.check_class(class_node)

    # Declares a name in the current scope; reports a redeclaration instead of storing a duplicate; links the leaf to its entry.
    def declare(self, leaf, kind, data_type, param_types=None):
        token = leaf.token
        clash = self.find_clash(token.lexeme, kind, param_types)
        entry = SymbolEntry(token.lexeme, kind, data_type, token.line, token.column,
                            param_types)
        if clash is not None:
            what = entry.signature() if kind == "method" else token.lexeme
            self.errors.report(
                token, f"{kind.capitalize()} '{what}' is already declared in this scope",
                f"First declared at line {clash.line}.")
            entry.scope = self.table.current  # linked for annotation, not stored
        else:
            self.table.declare(entry)
        leaf.symbol = entry
        leaf.type = data_type
        return entry

    # Finds an existing entry that makes a new declaration illegal (locals also clash with parameters and enclosing locals of the same method).
    def find_clash(self, name, kind, param_types):
        scope = self.table.current
        if kind in LOCAL_KINDS:
            # A local may shadow a field, but not a parameter or another local of the
            # same method: search outwards up to and including the method scope.
            while scope is not None and scope.kind in ("block", "method"):
                found = scope.find(name, LOCAL_KINDS)
                if found:
                    return found[0]
                scope = scope.parent
            return None
        for entry in scope.find(name, (kind,)):
            if kind != "method" or entry.param_types == param_types:
                return entry
        return None

    # Pass 1: declares a class, then its fields and method signatures in a new class scope.
    def collect_class(self, node):
        entry = self.declare(node.children[1], "class", "class")
        node.scope = self.table.enter(node.children[1].token.lexeme, "class")
        entry.members = node.scope
        for member in node.children[3].children:
            if member.name == "FieldDecl":
                self.declare(member.children[2], "field", type_name(member.children[1]))
            else:
                self.collect_method(member)
        self.table.exit()

    # Pass 1: reads a method's return type, parameter types and modifiers and declares it.
    def collect_method(self, node):
        modifiers, return_node, name_node, _, params = node.children[:5]
        return_type = return_node.children[0]
        if return_type.name == "Type":
            return_type = type_name(return_type)
        else:
            return_type = "void"
        param_types = [type_name(p.children[0]) for p in params.children
                       if p.name == "Param"]
        entry = self.declare(name_node.children[0], "method", return_type, param_types)
        entry.modifiers = [m.token.lexeme for m in modifiers.children]
        node.symbol = entry

    # Reports an error unless some class has 'public static void main'.
    def check_entry_point(self, program):
        for class_node in program.children:
            for entry in class_node.scope.find("main", ("method",)):
                if ("public" in entry.modifiers and "static" in entry.modifiers
                        and entry.return_type == "void"):
                    return
        self.errors.report(program.first_token(), "Missing entry point",
                           "No class declares 'public static void main'.")

    # Pass 2: checks field initializers and every method of a class.
    def check_class(self, node):
        self.current_class = node.scope
        self.table.current = node.scope
        for member in node.children[3].children:
            if member.name == "FieldDecl":
                if len(member.children) > 4:  # Modifiers Type IDENTIFIER = Expr ;
                    name = member.children[2]
                    self.check_initializer(name.symbol.type, member.children[4],
                                           f"Field '{name.token.lexeme}'")
            else:
                self.check_method(member)
        self.table.current = self.table.global_scope

    # Pass 2: enters the method scope, declares parameters, checks the body and the missing-return rule.
    def check_method(self, node):
        entry = node.symbol
        self.current_method = entry
        self.table.enter(entry.name, "method")
        for param in node.children[4].children:
            if param.name == "Param":
                self.declare(param.children[1], "parameter", type_name(param.children[0]))
        body = node.children[6]
        self.check_statement_list(body)  # the body shares the method scope
        if entry.return_type != "void" and not self.returns_on_all_paths(body):
            self.errors.report(
                node.children[2].first_token(), f"Missing return in method '{entry.name}'",
                f"A method declared as {entry.return_type} must return a value on every path.")
        self.table.exit()
        self.current_method = None
