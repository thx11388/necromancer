"""Tests for uploaded COBOL to MCP specification generation."""

from pathlib import Path

import pytest

from dashboard.generation_service import (
    ToolGenerationError,
    generate_uploaded_tool_specification,
)
from dashboard.upload_service import store_source_file


PROJECT_ROOT = Path(__file__).resolve().parents[1]

LOAN_PROGRAM = (
    PROJECT_ROOT / "examples/loan_system/loan_calculator.cbl"
).read_bytes()

LOAN_COPYBOOK = (
    PROJECT_ROOT / "examples/loan_system/copybooks/LOAN-RECORD.cpy"
).read_bytes()


@pytest.fixture
def upload_dir(tmp_path):
    return tmp_path


@pytest.fixture
def uploaded_loan(upload_dir):
    program = store_source_file(
        "loan_calculator.cbl",
        LOAN_PROGRAM,
        upload_dir=upload_dir,
    )

    store_source_file(
        "LOAN-RECORD.cpy",
        LOAN_COPYBOOK,
        upload_dir=upload_dir,
    )

    return program


def test_generates_loan_tool_specification(upload_dir, uploaded_loan):
    result = generate_uploaded_tool_specification(
        upload_id=uploaded_loan["upload_id"],
        tool_name="calculate_loan_payment",
        description="Calculate a loan payment.",
        upload_dir=upload_dir,
    )

    spec = result["specification"]

    assert spec["name"] == "calculate_loan_payment"
    assert spec["program"] == "LOANCALC"
    assert spec["input_schema"]["required"] == [
        "principal",
        "annual_rate",
        "months",
    ]
    assert spec["outputs"][0]["name"] == "monthly_payment"

    assert result["execution"] == "not_performed"
    assert result["registration"] == "not_performed"


def test_rejects_invalid_tool_name(upload_dir, uploaded_loan):
    with pytest.raises(ToolGenerationError, match="Invalid tool name"):
        generate_uploaded_tool_specification(
            upload_id=uploaded_loan["upload_id"],
            tool_name="Invalid Tool Name",
            description="Invalid name test.",
            upload_dir=upload_dir,
        )


def test_rejects_empty_description(upload_dir, uploaded_loan):
    with pytest.raises(ToolGenerationError, match="cannot be empty"):
        generate_uploaded_tool_specification(
            upload_id=uploaded_loan["upload_id"],
            tool_name="calculate_loan_payment",
            description="   ",
            upload_dir=upload_dir,
        )


def test_rejects_description_over_500_characters(
    upload_dir,
    uploaded_loan,
):
    with pytest.raises(ToolGenerationError, match="500 characters"):
        generate_uploaded_tool_specification(
            upload_id=uploaded_loan["upload_id"],
            tool_name="calculate_loan_payment",
            description="x" * 501,
            upload_dir=upload_dir,
        )


def test_rejects_unknown_upload(upload_dir):
    from uuid import uuid4

    with pytest.raises(ToolGenerationError, match="not found"):
        generate_uploaded_tool_specification(
            upload_id=str(uuid4()),
            tool_name="calculate_loan_payment",
            description="Calculate a loan payment.",
            upload_dir=upload_dir,
        )


def test_generation_does_not_modify_uploaded_sources(
    upload_dir,
    uploaded_loan,
):
    source_path = upload_dir / uploaded_loan["stored_filename"]
    original_bytes = source_path.read_bytes()

    generate_uploaded_tool_specification(
        upload_id=uploaded_loan["upload_id"],
        tool_name="calculate_loan_payment",
        description="Calculate a loan payment.",
        upload_dir=upload_dir,
    )

    assert source_path.read_bytes() == original_bytes
