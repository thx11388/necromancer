"""Tests for safe analysis of uploaded COBOL source files."""

from pathlib import Path

import pytest

from dashboard.analysis_service import (
    AnalysisServiceError,
    analyze_uploaded_program,
)
from dashboard.upload_service import store_source_file


PROJECT_ROOT = Path(__file__).resolve().parents[1]

LOAN_PROGRAM = (
    PROJECT_ROOT / "examples/loan_system/loan_calculator.cbl"
).read_bytes()

LOAN_COPYBOOK = (
    PROJECT_ROOT / "examples/loan_system/copybooks/LOAN-RECORD.cpy"
).read_bytes()


def upload_loan_sources(upload_dir):
    """Upload the existing loan example and its copybook."""

    program = store_source_file(
        "loan_calculator.cbl",
        LOAN_PROGRAM,
        upload_dir=upload_dir,
    )

    copybook = store_source_file(
        "LOAN-RECORD.cpy",
        LOAN_COPYBOOK,
        upload_dir=upload_dir,
    )

    return program, copybook


def test_analyzes_uploaded_program_with_copybook(tmp_path):
    program, _ = upload_loan_sources(tmp_path)

    result = analyze_uploaded_program(
        program["upload_id"],
        upload_dir=tmp_path,
    )

    assert result["upload"]["upload_id"] == program["upload_id"]
    assert result["upload"]["original_filename"] == "loan_calculator.cbl"

    analysis = result["analysis"]

    assert analysis["program"]["name"] == "LOANCALC"
    assert analysis["program"]["copybooks"] == ["LOAN-RECORD.cpy"]
    assert len(analysis["copybooks"]) == 1
    assert len(analysis["symbols"]) == 6
    assert len(analysis["data_flow"]) == 16
    assert len(analysis["dependencies"]) == 8
    assert len(analysis["control_flow"]) == 11


def test_rejects_invalid_upload_id(tmp_path):
    with pytest.raises(AnalysisServiceError, match="Invalid upload ID"):
        analyze_uploaded_program("not-a-uuid", upload_dir=tmp_path)


def test_rejects_unknown_upload_id(tmp_path):
    from uuid import uuid4

    with pytest.raises(AnalysisServiceError, match="not found"):
        analyze_uploaded_program(str(uuid4()), upload_dir=tmp_path)


def test_rejects_copybook_as_main_program(tmp_path):
    copybook = store_source_file(
        "LOAN-RECORD.cpy",
        LOAN_COPYBOOK,
        upload_dir=tmp_path,
    )

    with pytest.raises(
        AnalysisServiceError,
        match="Only .cbl and .cob",
    ):
        analyze_uploaded_program(
            copybook["upload_id"],
            upload_dir=tmp_path,
        )


def test_reports_missing_copybook(tmp_path):
    program = store_source_file(
        "loan_calculator.cbl",
        LOAN_PROGRAM,
        upload_dir=tmp_path,
    )

    with pytest.raises(
        AnalysisServiceError,
        match="Copybook source not provided",
    ):
        analyze_uploaded_program(
            program["upload_id"],
            upload_dir=tmp_path,
        )


def test_reports_ambiguous_copybook_uploads(tmp_path):
    program = store_source_file(
        "loan_calculator.cbl",
        LOAN_PROGRAM,
        upload_dir=tmp_path,
    )

    store_source_file(
        "LOAN-RECORD.cpy",
        LOAN_COPYBOOK,
        upload_dir=tmp_path,
    )

    store_source_file(
        "LOAN-RECORD.cpy",
        LOAN_COPYBOOK,
        upload_dir=tmp_path,
    )

    with pytest.raises(
        AnalysisServiceError,
        match="Ambiguous copybook source",
    ):
        analyze_uploaded_program(
            program["upload_id"],
            upload_dir=tmp_path,
        )


def test_reports_invalid_cobol_source(tmp_path):
    program = store_source_file(
        "invalid_program.cbl",
        b"THIS IS NOT A VALID COBOL PROGRAM.",
        upload_dir=tmp_path,
    )

    with pytest.raises(AnalysisServiceError):
        analyze_uploaded_program(
            program["upload_id"],
            upload_dir=tmp_path,
        )


def test_rejects_source_symlink_outside_upload_directory(tmp_path):
    outside_dir = tmp_path / "outside"
    upload_dir = tmp_path / "uploads"

    outside_dir.mkdir()
    upload_dir.mkdir()

    program = store_source_file(
        "loan_calculator.cbl",
        LOAN_PROGRAM,
        upload_dir=upload_dir,
    )

    source_path = upload_dir / program["stored_filename"]
    source_path.unlink()

    outside_source = outside_dir / program["stored_filename"]
    outside_source.write_bytes(LOAN_PROGRAM)
    source_path.symlink_to(outside_source)

    with pytest.raises(
        AnalysisServiceError,
        match="Uploaded source path is invalid",
    ):
        analyze_uploaded_program(
            program["upload_id"],
            upload_dir=upload_dir,
        )
