"""Data-flow analysis for the supported COBOL subset."""

import re
from dataclasses import dataclass

from analyzer.symbol_table import SymbolTable
from parser.models import ProgramDefinition, Statement


IDENTIFIER_PATTERN = re.compile(
    r"[A-Za-z][A-Za-z0-9-]*"
)


@dataclass(frozen=True)
class StatementFlow:
    """Read/write information for one COBOL statement."""

    kind: str
    line: int
    reads: tuple[str, ...]
    writes: tuple[str, ...]
    operands: tuple[str, ...]


def _extract_variables(
    operands: list[str],
    symbol_table: SymbolTable,
) -> tuple[str, ...]:
    """Extract declared variable references from operands."""

    variables = []

    for operand in operands:
        # Ignore quoted string literals.
        if (
            len(operand) >= 2
            and operand[0] in {"'", '"'}
            and operand[-1] == operand[0]
        ):
            continue

        for match in IDENTIFIER_PATTERN.finditer(operand):
            name = match.group().upper()

            if (
                symbol_table.get(name) is not None
                and name not in variables
            ):
                variables.append(name)

    return tuple(variables)


def _analyze_statement(
    statement: Statement,
    symbol_table: SymbolTable,
    results: list[StatementFlow],
) -> None:
    """Analyze one statement and recursively analyze its branches."""

    reads = ()
    writes = ()

    if statement.kind == "ACCEPT":
        writes = _extract_variables(
            statement.operands,
            symbol_table,
        )

    elif statement.kind == "COMPUTE":
        if statement.operands:
            writes = _extract_variables(
                statement.operands[:1],
                symbol_table,
            )

            reads = _extract_variables(
                statement.operands[2:],
                symbol_table,
            )

    elif statement.kind == "DISPLAY":
        reads = _extract_variables(
            statement.operands,
            symbol_table,
        )

    elif statement.kind == "IF":
        reads = _extract_variables(
            statement.operands,
            symbol_table,
        )

    results.append(
        StatementFlow(
            kind=statement.kind,
            line=statement.line,
            reads=reads,
            writes=writes,
            operands=tuple(statement.operands),
        )
    )

    for child in statement.body or []:
        _analyze_statement(child, symbol_table, results)

    for child in statement.else_body or []:
        _analyze_statement(child, symbol_table, results)


def analyze_data_flow(
    program: ProgramDefinition,
    symbol_table: SymbolTable,
) -> list[StatementFlow]:
    """Analyze reads and writes throughout a COBOL program."""

    results = []

    for statement in program.statements:
        _analyze_statement(statement, symbol_table, results)

    return results
