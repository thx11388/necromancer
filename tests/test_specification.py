import pytest

from generator.specification import (
    ToolSpecificationError,
    build_tool_specification,
)


@pytest.fixture
def loan_interface():
    return {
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
            {"kind": "DISPLAY", "reads": []},
            {"kind": "DISPLAY", "reads": ["WS-MONTHLY-PAYMENT"]},
        ],
    }


def test_build_loan_tool_specification(loan_interface):
    spec = build_tool_specification(
        loan_interface,
        "calculate_loan_payment",
        "Calculate the monthly payment for a loan.",
    )

    assert spec["name"] == "calculate_loan_payment"
    assert spec["program"] == "LOANCALC"

    assert list(spec["input_schema"]["properties"]) == [
        "principal",
        "annual_rate",
        "months",
    ]

    assert spec["input_schema"]["required"] == [
        "principal",
        "annual_rate",
        "months",
    ]

    assert spec["input_schema"]["properties"]["principal"]["type"] == "number"
    assert spec["input_schema"]["properties"]["months"]["type"] == "integer"
    assert spec["input_schema"]["additionalProperties"] is False

    assert len(spec["outputs"]) == 1
    assert spec["outputs"][0]["name"] == "monthly_payment"
    assert spec["outputs"][0]["cobol_field"] == "WS-MONTHLY-PAYMENT"


def test_preserves_cobol_metadata(loan_interface):
    spec = build_tool_specification(
        loan_interface,
        "calculate_loan_payment",
        "Calculate loan payment.",
    )

    principal = spec["input_schema"]["properties"]["principal"]

    assert principal["x-cobol-picture"] == "9(9)V99"
    assert principal["x-cobol-digits"] == 11
    assert principal["x-cobol-scale"] == 2


def test_rejects_invalid_tool_name(loan_interface):
    with pytest.raises(ToolSpecificationError):
        build_tool_specification(
            loan_interface,
            "Calculate Loan Payment",
            "Invalid tool name.",
        )


@pytest.mark.parametrize(
    "bad_name",
    ["1abc", "abc-def", "ABC", "abc def", "", "abc!", "_abc"],
)
def test_rejects_invalid_tool_names(loan_interface, bad_name):
    with pytest.raises(ToolSpecificationError):
        build_tool_specification(
            loan_interface,
            bad_name,
            "Invalid tool name.",
        )


def test_rejects_interface_without_inputs(loan_interface):
    loan_interface["data_flow"] = [
        {"kind": "DISPLAY", "reads": ["WS-MONTHLY-PAYMENT"]}
    ]

    with pytest.raises(ToolSpecificationError):
        build_tool_specification(
            loan_interface,
            "calculate_loan_payment",
            "Calculate loan payment.",
        )

def test_build_multi_output_tool_specification(loan_interface):
    loan_interface["symbols"].extend([
        {
            "name": "WS-INTEREST",
            "data_type": "DECIMAL",
            "picture": "9(9)V99",
            "digits": 11,
            "scale": 2,
        },
        {
            "name": "WS-TOTAL-AMOUNT",
            "data_type": "DECIMAL",
            "picture": "9(9)V99",
            "digits": 11,
            "scale": 2,
        },
    ])

    loan_interface["data_flow"] = [
        {"kind": "ACCEPT", "writes": ["WS-PRINCIPAL"]},
        {"kind": "ACCEPT", "writes": ["WS-ANNUAL-RATE"]},
        {"kind": "ACCEPT", "writes": ["WS-MONTHS"]},
        {
            "kind": "DISPLAY",
            "reads": ["WS-INTEREST"],
            "operands": ['"INTEREST AMOUNT:"', "WS-INTEREST"],
        },
        {
            "kind": "DISPLAY",
            "reads": ["WS-TOTAL-AMOUNT"],
            "operands": ['"TOTAL AMOUNT:"', "WS-TOTAL-AMOUNT"],
        },
    ]

    spec = build_tool_specification(
        loan_interface,
        "calculate_simple_interest",
        "Calculate simple interest and total amount.",
    )

    assert len(spec["outputs"]) == 2

    assert spec["outputs"][0]["name"] == "interest"
    assert spec["outputs"][0]["display_label"] == "INTEREST AMOUNT"

    assert spec["outputs"][1]["name"] == "total_amount"
    assert spec["outputs"][1]["display_label"] == "TOTAL AMOUNT"


def test_rejects_undeclared_output_field(loan_interface):
    """build_tool_specification raises when a DISPLAY field is absent from symbols."""
    loan_interface["data_flow"] = [
        {"kind": "ACCEPT", "writes": ["WS-PRINCIPAL"]},
        {"kind": "ACCEPT", "writes": ["WS-ANNUAL-RATE"]},
        {"kind": "ACCEPT", "writes": ["WS-MONTHS"]},
        # WS-UNDECLARED is referenced by DISPLAY but not present in symbols.
        {"kind": "DISPLAY", "reads": ["WS-UNDECLARED"]},
    ]

    with pytest.raises(ToolSpecificationError, match="Output field not declared"):
        build_tool_specification(
            loan_interface,
            "calculate_loan_payment",
            "Should raise before producing a spec.",
        )
