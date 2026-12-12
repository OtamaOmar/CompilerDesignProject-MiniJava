# Phase 2: the four parts joined into one recursive-descent parser.
from phase2.Omar_parser_core import ParserCore
from phase2.Hamza_declarations_parser import DeclarationParser
from phase2.Abdelrahman_statements_parser import StatementParser
from phase2.Seif_expressions_parser import ExpressionParser


class Parser(ParserCore, DeclarationParser, StatementParser, ExpressionParser):
    pass
