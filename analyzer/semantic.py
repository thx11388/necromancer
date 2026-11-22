"""Semantic validation for the supported COBOL subset."""

import re

from analyzer.symbol_table import SymbolTable
from parser.models import ProgramDefinition, Statement


class SemanticAnalysisError(Exception):
    """Raised when a program references undeclared variables."""


IDENTIFIER_PATTERN = re.compile(
    r"[A-Za-z][A-Za-z0-9-]*"
)

NON_VARIABLE_WORDS = {
    "OR",
    "AND",
    "NOT",
}


def _is_string_literal(value: str) -> bool:
    """Check whether an operand is a quoted string literal."""
    return (
        len(value) >= 2
        and value[0] in {"'", '"'}
        and value[-1] == value[0]
    )


def _validate_statement(
    statement: Statement,
    symbol_table: SymbolTable,
) -> None:
    """Validate variable references in one statement and its branches."""

    for operand in statement.operands:
        if _is_string_literal(operand):
            continue

        if not IDENTIFIER_PATTERN.fullmatch(operand):
            continue

        name = operand.upper()

        if name in NON_VARIABLE_WORDS:
            continue

        if symbol_table.get(name) is None:
            raise SemanticAnalysisError(
                f"Undeclared variable {name!r} "
                f"at line {statement.line}"
            )

    for child in statement.body or []:
        _validate_statement(child, symbol_table)

    for child in statement.else_body or []:
        _validate_statement(child, symbol_table)


def validate_program(
    program: ProgramDefinition,
    symbol_table: SymbolTable,
) -> None:
    """Validate all variable references in a parsed COBOL program."""

    for statement in program.statements:
        _validate_statement(statement, symbol_table)
