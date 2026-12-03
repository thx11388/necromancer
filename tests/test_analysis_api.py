"""API tests for uploaded COBOL program analysis."""

from pathlib import Path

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


def test_analyze_uploaded_program_successfully(upload_dir):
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

    original_bytes = (upload_dir / program["stored_filename"]).read_bytes()

    response = client.post(
        f"/api/analysis/{program['upload_id']}"
    )

    assert response.status_code == 200

    payload = response.json()
    assert payload["upload"]["upload_id"] == program["upload_id"]

    analysis = payload["analysis"]
    assert analysis["program"]["name"] == "LOANCALC"
    assert len(analysis["copybooks"]) == 1
    assert len(analysis["symbols"]) == 6
    assert len(analysis["data_flow"]) == 16
    assert len(analysis["dependencies"]) == 8
    assert len(analysis["control_flow"]) == 11

    # Analysis must not modify the uploaded source.
    assert (upload_dir / program["stored_filename"]).read_bytes() == original_bytes


def test_unknown_upload_returns_404():
    from uuid import uuid4

    response = client.post(f"/api/analysis/{uuid4()}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Uploaded source was not found."


def test_invalid_upload_id_returns_400():
    response = client.post("/api/analysis/not-a-uuid")

    assert response.status_code == 400
    assert "Invalid upload ID" in response.json()["detail"]


def test_copybook_upload_cannot_be_analyzed_as_program(upload_dir):
    copybook = store_source_file(
        "LOAN-RECORD.cpy",
        LOAN_COPYBOOK,
        upload_dir=upload_dir,
    )

    response = client.post(
        f"/api/analysis/{copybook['upload_id']}"
    )

    assert response.status_code == 400
    assert "Only .cbl and .cob" in response.json()["detail"]


def test_missing_copybook_returns_400(upload_dir):
    program = store_source_file(
        "loan_calculator.cbl",
        LOAN_PROGRAM,
        upload_dir=upload_dir,
    )

    response = client.post(
        f"/api/analysis/{program['upload_id']}"
    )

    assert response.status_code == 400
    assert "Copybook source not provided" in response.json()["detail"]


def test_invalid_cobol_returns_400(upload_dir):
    program = store_source_file(
        "invalid_program.cbl",
        b"THIS IS NOT A VALID COBOL PROGRAM.",
        upload_dir=upload_dir,
    )

    response = client.post(
        f"/api/analysis/{program['upload_id']}"
    )

    assert response.status_code == 400


@pytest.mark.parametrize("bad_id", [
    "../../../etc/passwd",
    "..%2F..%2Fetc%2Fpasswd",
    "not-a-uuid",
])
def test_analysis_rejects_path_traversal_upload_id(bad_id):
    response = client.post(f"/api/analysis/{bad_id}")
    assert response.status_code in (400, 404, 422)
