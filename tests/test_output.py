import pytest

from generator.specification import build_tool_specification
from runtime.output import (
    OutputExtractionError,
    extract_tool_outputs,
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


def test_extract_monthly_payment(loan_specification):
    stdout = (
        "ENTER PRINCIPAL:\n"
        "ENTER ANNUAL INTEREST RATE:\n"
        "ENTER LOAN DURATION IN MONTHS:\n"
        "MONTHLY PAYMENT:000000659.95\n"
    )

    result = extract_tool_outputs(loan_specification, stdout)

    assert result == {"monthly_payment": 659.95}


def test_extract_zero_interest_payment(loan_specification):
    stdout = "MONTHLY PAYMENT:000001000.00\n"

    result = extract_tool_outputs(loan_specification, stdout)

    assert result == {"monthly_payment": 1000.0}


def test_reject_missing_output(loan_specification):

    stdout = "PROGRAM COMPLETED\n"

    with pytest.raises(OutputExtractionError, match="Output field not found"):
        extract_tool_outputs(loan_specification, stdout)


def test_reject_non_text_output(loan_specification):
    with pytest.raises(OutputExtractionError, match="must be text"):
        extract_tool_outputs(loan_specification, None)


def test_reject_empty_output_specification():
    specification = {"outputs": []}

    with pytest.raises(OutputExtractionError, match="declares no outputs"):
        extract_tool_outputs(specification, "Some output")


def test_extract_output_with_leading_spaces(loan_specification):
    stdout = "MONTHLY PAYMENT:  000000659.95\n"

    result = extract_tool_outputs(loan_specification, stdout)

    assert result["monthly_payment"] == 659.95


def test_first_match_wins_when_spoofed_label_precedes_real_label(loan_specification):
    """An earlier spoofed label must not override the first real label match.

    The ^ anchor + re.MULTILINE means only line-start labels match, so
    'EVIL HEADER: 0' on its own line does NOT match 'MONTHLY PAYMENT'.
    The real MONTHLY PAYMENT label on a subsequent line is returned.
    """
    stdout = "EVIL HEADER: 0\nMONTHLY PAYMENT:659.95\n"
    result = extract_tool_outputs(loan_specification, stdout)
    assert result["monthly_payment"] == 659.95


def test_first_occurrence_returned_when_label_appears_twice(loan_specification):
    """When the same label appears twice, the first value is returned."""
    stdout = "MONTHLY PAYMENT:100.00\nMONTHLY PAYMENT:999.99\n"
    result = extract_tool_outputs(loan_specification, stdout)
    assert result["monthly_payment"] == 100.0


def test_bare_sign_with_no_digits_raises(loan_specification):
    """A label followed by a bare sign and no digits must raise OutputExtractionError."""
    stdout = "MONTHLY PAYMENT: -\n"
    with pytest.raises(OutputExtractionError):
        extract_tool_outputs(loan_specification, stdout)
def test_rejects_label_embedded_mid_line(loan_specification):
    stdout = (
        "UNTRUSTED PREFIX MONTHLY PAYMENT:0\n"
        "MONTHLY PAYMENT:659.95\n"
    )

    result = extract_tool_outputs(loan_specification, stdout)

    assert result["monthly_payment"] == 659.95
