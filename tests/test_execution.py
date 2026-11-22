import pytest

from generator.specification import build_tool_specification
from runtime.execution import (
    CobolExecutionError,
    execute_cobol_program,
)


@pytest.fixture
def loan_specification():
    interface = {
        "program": {"name": "LOANCALC"},
        "symbols": [
            {
                "name": "WS-PRINCIPAL",
                "data_type": "DECIMAL",
                "picture": "9(9)V99",
                "digits": 11,
                "scale": 2,
            },
            {
                "name": "WS-ANNUAL-RATE",
                "data_type": "DECIMAL",
                "picture": "9(2)V99",
                "digits": 4,
                "scale": 2,
            },
            {
                "name": "WS-MONTHS",
                "data_type": "INTEGER",
                "picture": "9(3)",
                "digits": 3,
                "scale": 0,
            },
            {
                "name": "WS-MONTHLY-PAYMENT",
                "data_type": "DECIMAL",
                "picture": "9(9)V99",
                "digits": 11,
                "scale": 2,
            },
        ],
        "data_flow": [
            {"kind": "ACCEPT", "writes": ["WS-PRINCIPAL"]},
            {"kind": "ACCEPT", "writes": ["WS-ANNUAL-RATE"]},
            {"kind": "ACCEPT", "writes": ["WS-MONTHS"]},
            {"kind": "DISPLAY", "reads": ["WS-MONTHLY-PAYMENT"]},
        ],
    }

    return build_tool_specification(
        interface,
        "calculate_loan_payment",
        "Calculate the monthly payment for a loan.",
    )


def test_execute_loan_calculator(loan_specification):
    output = execute_cobol_program(
        "examples/loan_system/loan_calculator",
        loan_specification,
        {
            "principal": 100000,
            "annual_rate": 5,
            "months": 240,
        },
    )

    assert "MONTHLY PAYMENT:" in output
    assert "000000659.95" in output


def test_execute_zero_interest_loan(loan_specification):
    output = execute_cobol_program(
        "examples/loan_system/loan_calculator",
        loan_specification,
        {
            "principal": 12000,
            "annual_rate": 0,
            "months": 12,
        },
    )

    assert "000001000.00" in output


def test_reject_missing_executable(loan_specification):
    with pytest.raises(CobolExecutionError, match="Executable not found"):
        execute_cobol_program(
            "does_not_exist",
            loan_specification,
            {
                "principal": 100000,
                "annual_rate": 5,
                "months": 240,
            },
        )


def test_reject_invalid_timeout(loan_specification):
    with pytest.raises(CobolExecutionError, match="Timeout"):
        execute_cobol_program(
            "examples/loan_system/loan_calculator",
            loan_specification,
            {
                "principal": 100000,
                "annual_rate": 5,
                "months": 240,
            },
            timeout=0,
        )
