import pytest

from generator.specification import build_tool_specification
from runtime.validation import (
    InputValidationError,
    validate_tool_inputs,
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


def test_accepts_valid_inputs(loan_specification):
    inputs = {
        "principal": 100000.0,
        "annual_rate": 5.0,
        "months": 240,
    }

    result = validate_tool_inputs(loan_specification, inputs)

    assert result == inputs


def test_rejects_missing_input(loan_specification):
    inputs = {
        "principal": 100000.0,
        "annual_rate": 5.0,
    }

    with pytest.raises(InputValidationError, match="Missing required"):
        validate_tool_inputs(loan_specification, inputs)


def test_rejects_unexpected_input(loan_specification):
    inputs = {
        "principal": 100000.0,
        "annual_rate": 5.0,
        "months": 240,
        "admin": True,
    }

    with pytest.raises(InputValidationError, match="Unexpected inputs"):
        validate_tool_inputs(loan_specification, inputs)


def test_rejects_string_for_number(loan_specification):
    inputs = {
        "principal": "100000",
        "annual_rate": 5.0,
        "months": 240,
    }

    with pytest.raises(InputValidationError, match="Invalid type"):
        validate_tool_inputs(loan_specification, inputs)


def test_rejects_float_for_integer(loan_specification):
    inputs = {
        "principal": 100000.0,
        "annual_rate": 5.0,
        "months": 240.0,
    }

    with pytest.raises(InputValidationError, match="Invalid type"):
        validate_tool_inputs(loan_specification, inputs)


def test_rejects_boolean_as_number(loan_specification):
    inputs = {
        "principal": True,
        "annual_rate": 5.0,
        "months": 240,
    }

    with pytest.raises(InputValidationError, match="Invalid type"):
        validate_tool_inputs(loan_specification, inputs)


def test_rejects_nan(loan_specification):
    inputs = {
        "principal": float("nan"),
        "annual_rate": 5.0,
        "months": 240,
    }

    with pytest.raises(InputValidationError, match="Invalid type"):
        validate_tool_inputs(loan_specification, inputs)


def test_rejects_non_object_inputs(loan_specification):
    with pytest.raises(InputValidationError, match="JSON object"):
        validate_tool_inputs(loan_specification, [100000, 5, 240])
