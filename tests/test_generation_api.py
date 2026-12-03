"""API tests for MCP tool specification generation."""

from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from dashboard.app import app
from dashboard.upload_service import store_source_file


PROJECT_ROOT = Path(__file__).resolve().parents[1]

LOAN_PROGRAM = (
    PROJECT_ROOT / "examples/loan_system/loan_calculator.cbl"
).read_bytes()

LOAN_COPYBOOK = (
    PROJECT_ROOT / "examples/loan_system/copybooks/LOAN-RECORD.cpy"
).read_bytes()

client = TestClient(app)


@pytest.fixture
def upload_dir(tmp_path, monkeypatch):
    monkeypatch.setattr("dashboard.app.UPLOAD_DIR", tmp_path)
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


def test_generate_tool_specification_successfully(
    upload_dir,
    uploaded_loan,
):
    response = client.post(
        f"/api/generation/{uploaded_loan['upload_id']}",
        json={
            "tool_name": "calculate_loan_payment",
            "description": "Calculate a loan payment.",
        },
    )

    assert response.status_code == 200

    result = response.json()
    specification = result["specification"]

    assert specification["name"] == "calculate_loan_payment"
    assert specification["program"] == "LOANCALC"
    assert specification["input_schema"]["required"] == [
        "principal",
        "annual_rate",
        "months",
    ]
    assert specification["outputs"][0]["name"] == "monthly_payment"

    assert result["execution"] == "not_performed"
    assert result["registration"] == "not_performed"


def test_generation_rejects_invalid_tool_name(
    upload_dir,
    uploaded_loan,
):
    response = client.post(
        f"/api/generation/{uploaded_loan['upload_id']}",
        json={
            "tool_name": "Invalid Tool",
            "description": "Invalid tool name.",
        },
    )

    assert response.status_code == 400
    assert "Invalid tool name" in response.json()["detail"]


@pytest.mark.parametrize(
    "bad_name",
    ["1abc", "abc-def", "ABC", "abc def", "", "abc!", "_abc"],
)
def test_api_rejects_invalid_tool_names(
    upload_dir,
    uploaded_loan,
    bad_name,
):
    response = client.post(
        f"/api/generation/{uploaded_loan['upload_id']}",
        json={
            "tool_name": bad_name,
            "description": "desc",
        },
    )

    assert response.status_code == 400


def test_generation_rejects_empty_description(
    upload_dir,
    uploaded_loan,
):
    response = client.post(
        f"/api/generation/{uploaded_loan['upload_id']}",
        json={
            "tool_name": "calculate_loan_payment",
            "description": "   ",
        },
    )

    assert response.status_code == 400
    assert "cannot be empty" in response.json()["detail"]


def test_generation_rejects_unknown_upload():
    response = client.post(
        f"/api/generation/{uuid4()}",
        json={
            "tool_name": "calculate_loan_payment",
            "description": "Calculate a loan payment.",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Uploaded source was not found."


def test_generation_rejects_missing_copybook(upload_dir):
    program = store_source_file(
        "loan_calculator.cbl",
        LOAN_PROGRAM,
        upload_dir=upload_dir,
    )

    response = client.post(
        f"/api/generation/{program['upload_id']}",
        json={
            "tool_name": "calculate_loan_payment",
            "description": "Calculate a loan payment.",
        },
    )

    assert response.status_code == 400
    assert "Copybook source not provided" in response.json()["detail"]


def test_generation_requires_request_fields(uploaded_loan):
    response = client.post(
        f"/api/generation/{uploaded_loan['upload_id']}",
        json={"tool_name": "calculate_loan_payment"},
    )

    assert response.status_code == 422


@pytest.mark.parametrize("bad_id", [
    "../../../etc/passwd",
    "..%2F..%2Fetc%2Fpasswd",
])
def test_generation_rejects_path_traversal_upload_id(bad_id):
    response = client.post(
        f"/api/generation/{bad_id}",
        json={"tool_name": "calculate_loan_payment", "description": "desc"},
    )
    assert response.status_code in (400, 404, 422)
