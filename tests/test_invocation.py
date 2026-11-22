
import pytest

from generator.specification import build_tool_specification
from runtime.invocation import invoke_tool
from runtime.execution import CobolExecutionError
from runtime.output import OutputExtractionError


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


@pytest.fixture
def loan_executable():
    return "examples/loan_system/loan_calculator"


def test_invoke_loan_tool_successfully(
    loan_specification,
    loan_executable,
):
    result = invoke_tool(
        executable_path=loan_executable,
        tool_specification=loan_specification,
        inputs={
            "principal": 100000,
            "annual_rate": 5,
            "months": 240,
        },
    )

    assert result == {"monthly_payment": 659.95}


def test_invoke_zero_interest_loan(
    loan_specification,
    loan_executable,
):
    result = invoke_tool(
        executable_path=loan_executable,
        tool_specification=loan_specification,
        inputs={
            "principal": 12000,
            "annual_rate": 0,
            "months": 12,
        },
    )

    assert result == {"monthly_payment": 1000.0}


def test_invoke_rejects_missing_executable(loan_specification):
    with pytest.raises(CobolExecutionError, match="Executable not found"):
        invoke_tool(
            executable_path="does_not_exist",
            tool_specification=loan_specification,
            inputs={
                "principal": 100000,
                "annual_rate": 5,
                "months": 240,
            },
        )


def test_invoke_rejects_missing_output(
    loan_specification,
    monkeypatch,
):
    import runtime.invocation

    monkeypatch.setattr(
        runtime.invocation,
        "execute_cobol_program",
        lambda **kwargs: "PROGRAM COMPLETED\n",
    )

    with pytest.raises(
        OutputExtractionError,
        match="Output field not found",
    ):
        invoke_tool(
            executable_path="unused",
            tool_specification=loan_specification,
            inputs={
                "principal": 100000,
                "annual_rate": 5,
                "months": 240,
            },
        )
