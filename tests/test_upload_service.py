"""Security tests for COBOL source uploads."""

import json

import pytest

from dashboard.upload_service import (
    MAX_UPLOAD_SIZE,
    UploadValidationError,
    list_source_files,
    store_source_file,
    validate_source_file,
)



VALID_SOURCE = b"IDENTIFICATION DIVISION.\nPROGRAM-ID. TESTPROG.\n"


@pytest.mark.parametrize("filename", [
    "program.cbl",
    "program.cob",
    "copybook.cpy",
    "PROGRAM.CBL",
])
def test_accepts_valid_source_extensions(filename):
    assert validate_source_file(filename, VALID_SOURCE) in {
        ".cbl", ".cob", ".cpy"
    }


@pytest.mark.parametrize("filename", [
    "",
    "../program.cbl",
    "../../etc/passwd.cbl",
    "/tmp/program.cbl",
    r"..\program.cbl",
    "program.exe",
    "program.cbl.exe",
    ".hidden.cbl",
    "program name.cbl",
    "program;test.cbl",
    "a" * 129 + ".cbl",
])
def test_rejects_unsafe_filenames(filename):
    with pytest.raises(UploadValidationError):
        validate_source_file(filename, VALID_SOURCE)


def test_rejects_empty_content():
    with pytest.raises(UploadValidationError, match="Empty"):
        validate_source_file("program.cbl", b"")


def test_rejects_oversized_content():
    content = b"A" * (MAX_UPLOAD_SIZE + 1)

    with pytest.raises(UploadValidationError, match="1 MB"):
        validate_source_file("program.cbl", content)


def test_accepts_content_at_size_limit():
    content = b"A" * MAX_UPLOAD_SIZE

    assert validate_source_file("program.cbl", content) == ".cbl"


def test_rejects_binary_content():
    with pytest.raises(UploadValidationError, match="NUL"):
        validate_source_file("program.cbl", b"COBOL\x00BINARY")


def test_rejects_invalid_utf8():
    with pytest.raises(UploadValidationError, match="UTF-8"):
        validate_source_file("program.cbl", b"\xff\xfe\xfa")


def test_rejects_non_bytes_content():
    with pytest.raises(UploadValidationError, match="bytes"):
        validate_source_file("program.cbl", "not bytes")


def test_stores_source_with_generated_filename(tmp_path):
    result = store_source_file(
        "loan_calculator.cbl",
        VALID_SOURCE,
        upload_dir=tmp_path,
    )

    assert result["original_filename"] == "loan_calculator.cbl"
    assert result["extension"] == ".cbl"
    assert result["size"] == len(VALID_SOURCE)
    assert result["status"] == "stored"

    stored_path = tmp_path / result["stored_filename"]

    assert stored_path.is_file()
    assert stored_path.read_bytes() == VALID_SOURCE
    assert result["stored_filename"] != "loan_calculator.cbl"


def test_does_not_overwrite_existing_upload(tmp_path, monkeypatch):
    from uuid import UUID

    upload_id = "12345678-1234-5678-1234-567812345678"

    class FixedUUID:
        def __str__(self):
            return upload_id

    monkeypatch.setattr(
        "dashboard.upload_service.uuid4",
        lambda: FixedUUID(),
    )

    destination = tmp_path / f"{upload_id}.cbl"
    destination.write_bytes(b"original")

    with pytest.raises(FileExistsError):
        store_source_file(
            "new_program.cbl",
            VALID_SOURCE,
            upload_dir=tmp_path,
        )

    assert destination.read_bytes() == b"original"



def test_stores_persistent_json_metadata(tmp_path):
    result = store_source_file(
        "loan_calculator.cbl",
        VALID_SOURCE,
        upload_dir=tmp_path,
    )

    metadata_path = tmp_path / f"{result['upload_id']}.json"

    assert metadata_path.is_file()

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

    assert metadata["upload_id"] == result["upload_id"]
    assert metadata["original_filename"] == "loan_calculator.cbl"
    assert metadata["stored_filename"] == result["stored_filename"]
    assert metadata["extension"] == ".cbl"
    assert metadata["size"] == len(VALID_SOURCE)
    assert metadata["status"] == "stored"
    assert metadata["uploaded_at"]


def test_lists_persisted_uploads(tmp_path):
    result = store_source_file(
        "loan_calculator.cbl",
        VALID_SOURCE,
        upload_dir=tmp_path,
    )

    uploads = list_source_files(upload_dir=tmp_path)

    assert len(uploads) == 1
    assert uploads[0]["upload_id"] == result["upload_id"]
    assert uploads[0]["original_filename"] == "loan_calculator.cbl"


def test_returns_empty_list_for_missing_directory(tmp_path):
    missing_directory = tmp_path / "missing"

    assert list_source_files(upload_dir=missing_directory) == []


def test_ignores_malformed_metadata(tmp_path):
    malformed_path = tmp_path / "invalid.json"
    malformed_path.write_text("{invalid json", encoding="utf-8")

    assert list_source_files(upload_dir=tmp_path) == []


def test_ignores_metadata_without_source_file(tmp_path):
    result = store_source_file(
        "loan_calculator.cbl",
        VALID_SOURCE,
        upload_dir=tmp_path,
    )

    source_path = tmp_path / result["stored_filename"]
    source_path.unlink()

    assert list_source_files(upload_dir=tmp_path) == []


def test_listing_does_not_expose_source_contents(tmp_path):
    store_source_file(
        "loan_calculator.cbl",
        VALID_SOURCE,
        upload_dir=tmp_path,
    )

    uploads = list_source_files(upload_dir=tmp_path)

    assert len(uploads) == 1
    assert "content" not in uploads[0]
    assert "IDENTIFICATION DIVISION" not in str(uploads)


def test_lists_multiple_uploads_newest_first(tmp_path):
    first = store_source_file(
        "first.cbl",
        VALID_SOURCE,
        upload_dir=tmp_path,
    )

    second = store_source_file(
        "second.cbl",
        VALID_SOURCE,
        upload_dir=tmp_path,
    )

    uploads = list_source_files(upload_dir=tmp_path)

    assert len(uploads) == 2
    assert uploads[0]["upload_id"] == second["upload_id"]
    assert uploads[1]["upload_id"] == first["upload_id"]


def test_rejects_copybook_with_path_traversal_filename():
    """A copybook with a path-traversal filename must be rejected."""
    with pytest.raises(UploadValidationError):
        validate_source_file("../../evil/FOO.cpy", VALID_SOURCE)


def test_listing_rejects_symlinked_source_file(tmp_path):
    result = store_source_file(
        "loan_calculator.cbl",
        VALID_SOURCE,
        upload_dir=tmp_path,
    )

    external_source = tmp_path.parent / "external.cbl"
    external_source.write_bytes(VALID_SOURCE)

    source_path = tmp_path / result["stored_filename"]
    source_path.unlink()
    source_path.symlink_to(external_source)

    assert list_source_files(upload_dir=tmp_path) == []
