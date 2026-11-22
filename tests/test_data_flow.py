"""Tests for COBOL data-flow analysis."""

from analyzer.data_flow import analyze_data_flow
from analyzer.symbol_table import build_symbol_table
from parser.copybook import parse_copybook_file
from parser.lexer import tokenize
from parser.program import parse_program


PROGRAM_PATH = "examples/loan_system/loan_calculator.cbl"
COPYBOOK_PATH = "examples/loan_system/copybooks/LOAN-RECORD.cpy"


def load_analysis():
    with open(PROGRAM_PATH, encoding="utf-8") as file:
        source = file.read()

    program = parse_program(tokenize(source))
    copybook = parse_copybook_file(COPYBOOK_PATH)
    symbol_table = build_symbol_table([copybook])

    return analyze_data_flow(program, symbol_table)


def test_analyze_returns_statement_flows():
    flows = load_analysis()

    assert len(flows) > 0
    assert all(flow.kind for flow in flows)


def test_accept_writes_input_variable():
    flows = load_analysis()

    principal_flow = next(
        flow for flow in flows
        if flow.kind == "ACCEPT"
        and "WS-PRINCIPAL" in flow.writes
    )

    assert principal_flow.reads == ()


def test_compute_reads_expression_and_writes_target():
    flows = load_analysis()

    payment_flow = next(
        flow for flow in flows
        if flow.kind == "COMPUTE"
        and "WS-MONTHLY-PAYMENT" in flow.writes
        and "WS-POWER" in flow.reads
    )

    assert "WS-PRINCIPAL" in payment_flow.reads
    assert "WS-MONTHLY-RATE" in payment_flow.reads


def test_if_condition_reads_variables():
    flows = load_analysis()

    first_if = next(
        flow for flow in flows
        if flow.kind == "IF"
    )

    assert "WS-PRINCIPAL" in first_if.reads
    assert "WS-MONTHS" in first_if.reads


def test_display_reads_monthly_payment():
    flows = load_analysis()

    payment_display = next(
        flow for flow in flows
        if flow.kind == "DISPLAY"
        and "WS-MONTHLY-PAYMENT" in flow.reads
    )

    assert "WS-MONTHLY-PAYMENT" in payment_display.reads


def test_nested_statements_are_analyzed():
    flows = load_analysis()

    compute_flows = [
        flow for flow in flows
        if flow.kind == "COMPUTE"
    ]

    assert len(compute_flows) >= 3

def test_display_preserves_original_operands():
    flows = load_analysis()

    payment_display = next(
        flow for flow in flows
        if flow.kind == "DISPLAY"
        and "WS-MONTHLY-PAYMENT" in flow.reads
    )

    assert "WS-MONTHLY-PAYMENT" in payment_display.operands

    assert any(
        "MONTHLY PAYMENT:" in operand
        for operand in payment_display.operands
    )
