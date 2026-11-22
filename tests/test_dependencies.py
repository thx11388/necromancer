"""Tests for COBOL dependency graph construction."""

from analyzer.data_flow import analyze_data_flow
from analyzer.dependencies import build_dependency_graph
from analyzer.symbol_table import build_symbol_table
from parser.copybook import parse_copybook_file
from parser.lexer import tokenize
from parser.program import parse_program


def load_dependencies():
    with open(
        "examples/loan_system/loan_calculator.cbl",
        encoding="utf-8",
    ) as file:
        program = parse_program(tokenize(file.read()))

    copybook = parse_copybook_file(
        "examples/loan_system/copybooks/LOAN-RECORD.cpy"
    )

    table = build_symbol_table([copybook])
    flows = analyze_data_flow(program, table)

    return build_dependency_graph(flows)


def test_build_dependency_graph():
    dependencies = load_dependencies()

    assert len(dependencies) > 0


def test_annual_rate_contributes_to_monthly_rate():
    dependencies = load_dependencies()

    assert any(
        edge.source == "WS-ANNUAL-RATE"
        and edge.target == "WS-MONTHLY-RATE"
        for edge in dependencies
    )


def test_monthly_rate_and_months_contribute_to_power():
    dependencies = load_dependencies()

    assert any(
        edge.source == "WS-MONTHLY-RATE"
        and edge.target == "WS-POWER"
        for edge in dependencies
    )

    assert any(
        edge.source == "WS-MONTHS"
        and edge.target == "WS-POWER"
        for edge in dependencies
    )


def test_both_payment_calculation_paths_are_preserved():
    dependencies = load_dependencies()

    payment_sources = {
        edge.source
        for edge in dependencies
        if edge.target == "WS-MONTHLY-PAYMENT"
    }

    assert payment_sources == {
        "WS-PRINCIPAL",
        "WS-MONTHS",
        "WS-MONTHLY-RATE",
        "WS-POWER",
    }


def test_dependencies_preserve_source_line():
    dependencies = load_dependencies()

    assert all(edge.line > 0 for edge in dependencies)
