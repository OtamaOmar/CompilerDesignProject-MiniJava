# Phase 3 - Omar: scoped symbol table, type helpers, semantic error reporting, table dump.
# Extends the Phase 1 identifier table (Seif_names.SymbolTable) with kind, type and scope.

ERROR = "error"  # special type for a failed expression; compatible with everything
NUMERIC = ("int", "float")


def type_name(type_node):
    """'int', 'String', 'int[]' ... from a Type parse node."""
    return "".join(child.token.lexeme for child in type_node.children)


def a_value(data_type):
    """'a String value' / 'an int value' for error messages."""
    article = "an" if data_type[0] in "aeiou" else "a"
    return f"{article} {data_type} value"


def compatible(target, source):
    """Same type, int widened to float, or an error type (to stop cascades)."""
    if ERROR in (target, source):
        return True
    return target == source or (target == "float" and source == "int")


class SymbolEntry:
    # Stores one declared entity: name, kind, type, declaring scope, position, and for methods the parameter and return types.
    def __init__(self, name, kind, data_type, line, column, param_types=None):
        self.name = name
        self.kind = kind            # class, field, method, parameter, variable
        self.type = data_type       # for methods: the return type
        self.scope = None           # Scope it belongs to (set by SymbolTable.declare)
        self.line = line
        self.column = column
        self.param_types = param_types   # methods only
        self.return_type = data_type if kind == "method" else None
        self.modifiers = []
        self.members = None         # classes only: the class Scope

    # Returns a method's signature as 'name(type, type)'.
    def signature(self):
        return f"{self.name}({', '.join(self.param_types)})"

    # Returns a short text for the annotated tree, e.g. 'variable age @ A.main, line 3'.
    def describe(self):
        name = self.signature() if self.kind == "method" else self.name
        return f"{self.kind} {name} @ {self.scope.name}, line {self.line}"


class Scope:
    # Creates a scope with a name, kind, link to its enclosing scope and an empty entry list.
    def __init__(self, name, kind, parent):
        self.name = name
        self.kind = kind            # global, class, method, block
        self.parent = parent
        self.entries = []

    # Returns the entries in this scope only that match the name and one of the kinds.
    def find(self, name, kinds):
        return [e for e in self.entries if e.name == name and e.kind in kinds]


class SymbolTable:
    # Creates the global scope and makes it current.
    def __init__(self):
        self.global_scope = Scope("global", "global", None)
        self.current = self.global_scope
        self.all_scopes = [self.global_scope]  # kept after exit, for the dump
        self.block_count = 0

    # Creates a child scope of the current one and makes it current.
    def enter(self, name, kind):
        if kind == "block":
            self.block_count = self.block_count + 1
            name = f"{name}#{self.block_count}"
        if self.current is not self.global_scope:
            name = f"{self.current.name}.{name}"
        scope = Scope(name, kind, self.current)
        self.all_scopes.append(scope)
        self.current = scope
        return scope

    # Leaves the current scope and returns to its enclosing scope.
    def exit(self):
        self.current = self.current.parent

    # Adds an entry to the current scope and links the entry to that scope.
    def declare(self, entry):
        entry.scope = self.current
        self.current.entries.append(entry)
        return entry

    # Searches from the current scope outward and returns the first matching entry, or None.
    def lookup(self, name, kinds):
        scope = self.current
        while scope is not None:
            found = scope.find(name, kinds)
            if found:
                return found[0]
            scope = scope.parent
        return None

    # Returns the contents of every scope (including exited ones) as text lines.
    def dump(self):
        lines = []
        header = f"  {'Name':<14}{'Kind':<11}{'Type':<10}{'Line':<6}{'Col':<5}Details"
        for scope in self.all_scopes:
            parent = scope.parent.name if scope.parent else "-"
            lines.append(f"Scope: {scope.name} ({scope.kind}, enclosing: {parent})")
            if not scope.entries:
                lines.append("  (no entries)")
                continue
            lines.append(header)
            for e in scope.entries:
                details = ""
                if e.kind == "method":
                    details = (f"params: ({', '.join(e.param_types)}), "
                               f"returns: {e.return_type}")
                    if e.modifiers:
                        details = details + f", modifiers: {' '.join(e.modifiers)}"
                lines.append(f"  {e.name:<14}{e.kind:<11}{e.type:<10}"
                             f"{e.line:<6}{e.column:<5}{details}".rstrip())
        return lines


class SemanticErrors:
    # Starts with an empty message list.
    def __init__(self):
        self.messages = []

    # Records 'Semantic Error: <title> at line L, column C.' plus optional detail text.
    def report(self, token, title, detail=None):
        text = f"Semantic Error: {title} at line {token.line}, column {token.column}."
        if detail:
            text = text + " " + detail
        self.messages.append(text)
