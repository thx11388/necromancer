"""HTTP API tests for COBOL source uploads."""

from fastapi.testclient import TestClient

from dashboard.app import app

client = TestClient(app)


def test_upload_valid_cobol_source(tmp_path, monkeypatch):
    monkeypatch.setattr("dashboard.app.UPLOAD_DIR", tmp_path)

    source = b"IDENTIFICATION DIVISION.\nPROGRAM-ID. TESTPROG.\n"

    response = client.post(
        "/api/uploads",
        files={"file": ("test_program.cbl", source, "text/plain")},
    )

    assert response.status_code == 201

    data = response.json()

    assert data["upload"]["original_filename"] == "test_program.cbl"
    assert data["upload"]["extension"] == ".cbl"
    assert data["execution"] == "not_performed"

    stored_path = tmp_path / data["upload"]["stored_filename"]

    assert stored_path.is_file()
    assert stored_path.read_bytes() == source


def test_upload_rejects_invalid_extension(tmp_path, monkeypatch):
    monkeypatch.setattr("dashboard.app.UPLOAD_DIR", tmp_path)

    response = client.post(
        "/api/uploads",
        files={"file": ("program.exe", b"not allowed", "text/plain")},
    )

    assert response.status_code == 400
    assert not list(tmp_path.iterdir())


def test_upload_rejects_path_traversal(tmp_path, monkeypatch):
    monkeypatch.setattr("dashboard.app.UPLOAD_DIR", tmp_path)

    response = client.post(
        "/api/uploads",
        files={"file": ("../program.cbl", b"IDENTIFICATION DIVISION.", "text/plain")},
    )

    assert response.status_code == 400
    assert not list(tmp_path.iterdir())


def test_upload_rejects_empty_file(tmp_path, monkeypatch):
    monkeypatch.setattr("dashboard.app.UPLOAD_DIR", tmp_path)

    response = client.post(
        "/api/uploads",
        files={"file": ("empty.cbl", b"", "text/plain")},
    )

    assert response.status_code == 400
    assert not list(tmp_path.iterdir())


def test_upload_rejects_oversized_file(tmp_path, monkeypatch):
    monkeypatch.setattr("dashboard.app.UPLOAD_DIR", tmp_path)

    from dashboard.upload_service import MAX_UPLOAD_SIZE

    response = client.post(
        "/api/uploads",
        files={
            "file": (
                "large.cbl",
                b"A" * (MAX_UPLOAD_SIZE + 1),
                "text/plain",
            )
        },
    )

    assert response.status_code == 413
    assert not list(tmp_path.iterdir())


def test_list_uploads_returns_persisted_metadata(tmp_path, monkeypatch):
    monkeypatch.setattr("dashboard.app.UPLOAD_DIR", tmp_path)

    source = b"IDENTIFICATION DIVISION.\nPROGRAM-ID. TESTPROG.\n"

    upload_response = client.post(
        "/api/uploads",
        files={"file": ("test_program.cbl", source, "text/plain")},
    )

    assert upload_response.status_code == 201

    response = client.get("/api/uploads")

    assert response.status_code == 200

    data = response.json()

    assert data["count"] == 1
    assert len(data["uploads"]) == 1
    assert data["uploads"][0]["original_filename"] == "test_program.cbl"
    assert data["uploads"][0]["extension"] == ".cbl"
    assert "content" not in data["uploads"][0]


def test_list_uploads_returns_empty_collection(tmp_path, monkeypatch):
    monkeypatch.setattr("dashboard.app.UPLOAD_DIR", tmp_path)

    response = client.get("/api/uploads")

    assert response.status_code == 200
    assert response.json() == {
        "uploads": [],
        "count": 0,
    }


def test_upload_history_survives_separate_requests(tmp_path, monkeypatch):
    monkeypatch.setattr("dashboard.app.UPLOAD_DIR", tmp_path)

    source = b"IDENTIFICATION DIVISION.\nPROGRAM-ID. PERSIST.\n"

    upload_response = client.post(
        "/api/uploads",
        files={"file": ("persistent.cbl", source, "text/plain")},
    )

    assert upload_response.status_code == 201

    # A separate request reads the persisted metadata from disk.
    history_response = client.get("/api/uploads")

    assert history_response.status_code == 200
    assert history_response.json()["count"] == 1
    assert (
        history_response.json()["uploads"][0]["original_filename"]
        == "persistent.cbl"
    )
