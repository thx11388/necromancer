"""API tests for natural-language agent requests."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from dashboard.app import app


client = TestClient(app)


def mock_orchestrator(monkeypatch, response):
    """Replace the real orchestrator with a deterministic async fake."""

    class FakeOrchestrator:
        async def process(self, request):
            return response

    monkeypatch.setattr(
        "dashboard.app.AgentOrchestrator",
        FakeOrchestrator,
    )


def test_agent_api_success(monkeypatch):
    expected_result = {
        "monthly_payment": 438.71,
    }

    mock_orchestrator(
        monkeypatch,
        SimpleNamespace(
            success=True,
            message="Calculation completed successfully.",
            tool_name="calculate_loan_payment",
            tool_result=expected_result,
        ),
    )

    response = client.post(
        "/api/agent",
        json={
            "request": (
                "Calculate monthly payment for principal 10000, "
                "annual rate 5%, over 24 months."
            ),
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "message": "Calculation completed successfully.",
        "tool_name": "calculate_loan_payment",
        "tool_result": expected_result,
    }


@pytest.mark.parametrize(
    "message",
    [
        "I need the following information: principal, annual_rate.",
        "I can currently handle loan payment and simple-interest calculations.",
    ],
)
def test_agent_api_returns_understanding_failures(monkeypatch, message):
    mock_orchestrator(
        monkeypatch,
        SimpleNamespace(
            success=False,
            message=message,
            tool_name=None,
            tool_result=None,
        ),
    )

    response = client.post(
        "/api/agent",
        json={"request": "Calculate something."},
    )

    assert response.status_code == 200
    assert response.json()["success"] is False
    assert response.json()["message"] == message
    assert response.json()["tool_result"] is None


def test_agent_api_returns_execution_failure(monkeypatch):
    mock_orchestrator(
        monkeypatch,
        SimpleNamespace(
            success=False,
            message="Tool execution failed: MCP server unavailable.",
            tool_name="calculate_loan_payment",
            tool_result=None,
        ),
    )

    response = client.post(
        "/api/agent",
        json={
            "request": (
                "Calculate loan payment for principal 10000, "
                "rate 5%, over 24 months."
            ),
        },
    )

    assert response.status_code == 200
    assert response.json()["success"] is False
    assert response.json()["tool_name"] == "calculate_loan_payment"
    assert response.json()["tool_result"] is None
    assert "MCP server unavailable" in response.json()["message"]


def test_agent_api_rejects_empty_request():
    response = client.post(
        "/api/agent",
        json={"request": ""},
    )

    assert response.status_code == 422


def test_agent_api_rejects_missing_request():
    response = client.post(
        "/api/agent",
        json={},
    )

    assert response.status_code == 422


def test_agent_api_rejects_request_over_2000_characters():
    response = client.post(
        "/api/agent",
        json={"request": "x" * 2001},
    )

    assert response.status_code == 422
