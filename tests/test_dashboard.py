"""Tests for the Necromancer web dashboard."""

from fastapi.testclient import TestClient

from dashboard.app import app

client = TestClient(app)


def test_dashboard_homepage():
    response = client.get("/")

    assert response.status_code == 200
    assert "Necromancer" in response.text
    assert "COBOL" in response.text


def test_dashboard_status_endpoint():
    response = client.get("/api/status")

    assert response.status_code == 200

    data = response.json()

    assert data["program_count"] == 2
    assert data["ready_count"] == 2
    assert data["tool_count"] == 2
    assert data["project_status"] == "Ready"

    names = {program["name"] for program in data["programs"]}

    assert names == {
        "calculate_loan_payment",
        "calculate_simple_interest",
    }


def test_dashboard_program_readiness_fields():
    response = client.get("/api/status")
    programs = response.json()["programs"]

    for program in programs:
        assert "interface_ready" in program
        assert "executable_ready" in program
        assert "ready" in program

        assert program["ready"] == (
            program["interface_ready"]
            and program["executable_ready"]
        )


def test_dashboard_health_check():
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "necromancer-dashboard",
    }
