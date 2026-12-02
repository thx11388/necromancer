"""Golden-value tests for the trusted COBOL example programs."""

import json
from pathlib import Path

import pytest

from generator.specification import build_tool_specification
from runtime.invocation import invoke_tool


ROOT = Path(__file__).resolve().parents[1]

CASES = [
    pytest.param(
        "build/interface.json",
        "examples/loan_system/loan_calculator",
        "calculate_loan_payment",
        {
            "principal": 100000,
            "annual_rate": 5,
            "months": 240,
        },
        {"monthly_payment": 659.95},
        id="loan-standard",
    ),
    pytest.param(
        "build/interface.json",
        "examples/loan_system/loan_calculator",
        "calculate_loan_payment",
        {
            "principal": 12000,
            "annual_rate": 0,
            "months": 12,
        },
        {"monthly_payment": 1000.0},
        id="loan-zero-interest",
    ),
    pytest.param(
        "build/interface.json",
        "examples/loan_system/loan_calculator",
        "calculate_loan_payment",
        {
            "principal": 10000,
            "annual_rate": 5,
            "months": 24,
        },
        {"monthly_payment": 438.71},
        id="loan-short-term",
    ),
    pytest.param(
        "build/interest_interface.json",
        "examples/interest_system/simple_interest",
        "calculate_simple_interest",
        {
            "principal": 10000,
            "annual_rate": 5,
            "years": 2,
        },
        {"interest": 1000.0, "total_amount": 11000.0},
        id="simple-interest-standard",
    ),
    pytest.param(
        "build/interest_interface.json",
        "examples/interest_system/simple_interest",
        "calculate_simple_interest",
        {
            "principal": 1250.75,
            "annual_rate": 0,
            "years": 3,
        },
        {"interest": 0.0, "total_amount": 1250.75},
        id="simple-interest-zero-rate",
    ),
    pytest.param(
        "build/interest_interface.json",
        "examples/interest_system/simple_interest",
        "calculate_simple_interest",
        {
            "principal": 25000,
            "annual_rate": 3.5,
            "years": 4,
        },
        {"interest": 3500.0, "total_amount": 28500.0},
        id="simple-interest-fractional-rate",
    ),
]


@pytest.mark.parametrize(
    "interface_path, executable_path, tool_name, inputs, expected",
    CASES,
)
def test_cobol_results_match_golden_values(
    interface_path,
    executable_path,
    tool_name,
    inputs,
    expected,
):
    with (ROOT / interface_path).open() as file:
        interface = json.load(file)

    specification = build_tool_specification(
        interface,
        tool_name,
        "Golden-value regression test.",
    )

    actual = invoke_tool(
        executable_path=ROOT / executable_path,
        tool_specification=specification,
        inputs=inputs,
    )

    assert actual == expected
