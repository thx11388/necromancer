from pathlib import Path

from analyzer.control_flow import build_control_flow
from parser.copybook import parse_copybook
from parser.lexer import tokenize
from parser.program import parse_program


EXAMPLE_DIR = Path("examples/loan_system")


def load_loan_program():
    program_path = EXAMPLE_DIR / "loan_calculator.cbl"
    copybook_path = EXAMPLE_DIR / "copybooks" / "LOAN-RECORD.cpy"

    program = parse_program(tokenize(program_path.read_text()))
    copybook = parse_copybook(copybook_path.read_text())

    return program, copybook


def test_build_control_flow_preserves_top_level_if_conditions():
    program, _ = load_loan_program()

    control_flow = build_control_flow(program)
    if_nodes = [node for node in control_flow if node.kind == "IF"]

    assert len(if_nodes) == 2
    assert "WS-PRINCIPAL" in " ".join(if_nodes[0].operands)
    assert "WS-MONTHS" in " ".join(if_nodes[0].operands)
    assert "WS-MONTHLY-RATE" in " ".join(if_nodes[1].operands)


def test_invalid_loan_branch_is_preserved():
    program, _ = load_loan_program()

    control_flow = build_control_flow(program)
    first_if = next(node for node in control_flow if node.kind == "IF")

    assert [node.kind for node in first_if.then_branch] == [
        "DISPLAY",
        "STOP",
    ]


def test_zero_interest_branch_calculates_simple_payment():
    program, _ = load_loan_program()

    control_flow = build_control_flow(program)
    if_nodes = [node for node in control_flow if node.kind == "IF"]
    zero_interest_if = if_nodes[1]

    assert len(zero_interest_if.then_branch) == 1
    assert zero_interest_if.then_branch[0].kind == "COMPUTE"
    assert "WS-MONTHLY-PAYMENT" in zero_interest_if.then_branch[0].operands[0]


def test_nonzero_interest_branch_calculates_compound_payment():
    program, _ = load_loan_program()

    control_flow = build_control_flow(program)
    if_nodes = [node for node in control_flow if node.kind == "IF"]
    zero_interest_if = if_nodes[1]

    assert [node.kind for node in zero_interest_if.else_branch] == [
        "COMPUTE",
        "COMPUTE",
    ]


def test_nested_if_branches_are_preserved():
    program, copybook = load_loan_program()

    # The loan example has top-level IF statements.
    # This test verifies that the control-flow builder also supports
    # manually constructed nested IF statements.
    from parser.models import ProgramDefinition, Statement

    nested = Statement(
        kind="IF",
        line=1,
        operands=["WS-PRINCIPAL", ">", "0"],
        body=[
            Statement(
                kind="IF",
                line=2,
                operands=["WS-MONTHS", ">", "0"],
                body=[
                    Statement(
                        kind="STOP",
                        line=3,
                        operands=["RUN"],
                    )
                ],
            )
        ],
    )

    nested_program = ProgramDefinition(
        name="NESTED",
        copybooks=[],
        statements=[nested],
    )

    control_flow = build_control_flow(nested_program)

    outer_if = control_flow[0]
    inner_if = outer_if.then_branch[0]

    assert outer_if.kind == "IF"
    assert inner_if.kind == "IF"
    assert inner_if.then_branch[0].kind == "STOP"
