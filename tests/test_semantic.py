"""Tests for COBOL semantic analysis."""

from dataclasses import replace

import pytest

from analyzer.semantic import (
    SemanticAnalysisError,
    validate_program,
)
from analyzer.symbol_table import build_symbol_table
from parser.copybook import parse_copybook_file
from parser.lexer import tokenize
from parser.models import Statement
from parser.program import parse_program


PROGRAM_PATH = "examples/loan_system/loan_calculator.cbl"
COPYBOOK_PATH = "examples/loan_system/copybooks/LOAN-RECORD.cpy"


def load_loan_program():
    with open(PROGRAM_PATH, encoding="utf-8") as file:
        source = file.read()

    return parse_program(tokenize(source))


def load_loan_symbol_table():
    copybook = parse_copybook_file(COPYBOOK_PATH)
    return build_symbol_table([copybook])


def test_validate_complete_loan_program():
    program = load_loan_program()
    symbol_table = load_loan_symbol_table()

    validate_program(program, symbol_table)


def test_reject_undeclared_variable():
    program = load_loan_program()
    symbol_table = load_loan_symbol_table()

    invalid_statement = Statement(
        kind="ACCEPT",
        line=99,
        operands=["WS-UNKNOWN"],
    )

    invalid_program = replace(
        program,
        statements=program.statements + [invalid_statement],
    )

    with pytest.raises(
        SemanticAnalysisError,
        match="Undeclared variable 'WS-UNKNOWN'",
    ):
        validate_program(invalid_program, symbol_table)


def test_validate_nested_if_statements():
    program = load_loan_program()
    symbol_table = load_loan_symbol_table()

    validate_program(program, symbol_table)

    # The loan program contains nested statement branches.
    assert any(
        statement.kind == "IF"
        for statement in program.statements
    )


def test_reject_unknown_variable_in_nested_branch():
    program = load_loan_program()
    symbol_table = load_loan_symbol_table()

    first_if = next(
        statement
        for statement in program.statements
        if statement.kind == "IF"
    )

    invalid_child = Statement(
        kind="ACCEPT",
        line=100,
        operands=["WS-UNDECLARED"],
    )

    invalid_if = replace(
        first_if,
        body=(first_if.body or []) + [invalid_child],
    )

    statements = list(program.statements)
    statements[statements.index(first_if)] = invalid_if

    invalid_program = replace(
        program,
        statements=statements,
    )

    with pytest.raises(
        SemanticAnalysisError,
        match="WS-UNDECLARED",
    ):
        validate_program(invalid_program, symbol_table)
