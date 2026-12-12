# Phase 3: the four parts joined into one semantic analyzer.
from phase3.Omar_symbol_table import SymbolTable, SemanticErrors
from phase3.Hamza_declarations_checker import DeclarationChecker
from phase3.Abdelrahman_statements_checker import StatementChecker
from phase3.Seif_expressions_checker import ExpressionChecker


class SemanticAnalyzer(DeclarationChecker, StatementChecker, ExpressionChecker):
    # Creates the symbol table and error list, and tracks the class and method being checked.
    def __init__(self):
        self.table = SymbolTable()
        self.errors = SemanticErrors()
        self.current_class = None
        self.current_method = None
