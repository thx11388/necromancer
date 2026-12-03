"""Tests for deterministic agent orchestration."""

import asyncio

from agent.orchestrator import AgentOrchestrator, AgentResponse


class FakeMCPClient:
    """In-memory MCP client for orchestrator unit tests."""

    def __init__(self):
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        return None

    async def discover_tools(self):
        return [
            {"name": "calculate_loan_payment"},
            {"name": "calculate_simple_interest"},
        ]

    async def call_tool(self, name, arguments):
        self.calls.append((name, arguments))

        if name == "calculate_loan_payment":
            return {"monthly_payment": 438.71}

        if name == "calculate_simple_interest":
            return {"interest": 1000.0, "total_amount": 11000.0}

        raise RuntimeError(f"Unexpected tool: {name}")


def test_loan_request_invokes_correct_tool():
    fake_client = FakeMCPClient()
    agent = AgentOrchestrator(client_factory=lambda: fake_client)

    result = asyncio.run(agent.process(
        "Calculate the monthly payment for a loan with principal "
        "10000, annual rate 5%, over 24 months."
    ))

    assert result.success is True
    assert result.tool_name == "calculate_loan_payment"
    assert result.tool_result == {"monthly_payment": 438.71}
    assert len(fake_client.calls) == 1
    assert fake_client.calls[0][1] == {
        "principal": 10000.0,
        "annual_rate": 5.0,
        "months": 24,
    }


def test_simple_interest_request_invokes_correct_tool():
    fake_client = FakeMCPClient()
    agent = AgentOrchestrator(client_factory=lambda: fake_client)

    result = asyncio.run(agent.process(
        "Calculate simple interest on principal 10000 at 5% for 2 years."
    ))

    assert result.success is True
    assert result.tool_name == "calculate_simple_interest"
    assert result.tool_result == {
        "interest": 1000.0,
        "total_amount": 11000.0,
    }


def test_missing_parameters_do_not_invoke_tool():
    fake_client = FakeMCPClient()
    agent = AgentOrchestrator(client_factory=lambda: fake_client)

    result = asyncio.run(agent.process(
        "Calculate a loan payment with principal 10000."
    ))

    assert isinstance(result, AgentResponse)
    assert result.success is False
    assert "annual_rate" in result.message
    assert "months" in result.message
    assert fake_client.calls == []


def test_unsupported_request_does_not_invoke_tool():
    fake_client = FakeMCPClient()
    agent = AgentOrchestrator(client_factory=lambda: fake_client)

    result = asyncio.run(agent.process("What is the weather today?"))

    assert result.success is False
    assert fake_client.calls == []


def test_invalid_principal_does_not_invoke_tool():
    fake_client = FakeMCPClient()
    agent = AgentOrchestrator(client_factory=lambda: fake_client)

    result = asyncio.run(agent.process(
        "Calculate a loan payment with principal 0, annual rate 5%, "
        "over 24 months."
    ))

    assert result.success is False
    assert "greater than zero" in result.message
    assert fake_client.calls == []


def test_unavailable_tool_is_reported():
    class MissingToolClient(FakeMCPClient):
        async def discover_tools(self):
            return []

    fake_client = MissingToolClient()
    agent = AgentOrchestrator(client_factory=lambda: fake_client)

    result = asyncio.run(agent.process(
        "Calculate simple interest on principal 10000 at 5% for 2 years."
    ))

    assert result.success is False
    assert "unavailable" in result.message
    assert fake_client.calls == []



def test_valid_thousands_separator_is_accepted():
    agent = AgentOrchestrator()

    result = agent.understand_request(
        "Calculate a loan payment with principal 10,000, "
        "rate 5%, over 24 months."
    )

    assert result == (
        "calculate_loan_payment",
        {
            "principal": 10000.0,
            "annual_rate": 5.0,
            "months": 24,
        },
    )


def test_malformed_thousands_separator_is_rejected():
    agent = AgentOrchestrator()

    result = agent.understand_request(
        "Calculate a loan payment with principal 10,00,0, "
        "rate 5%, over 24 months."
    )

    assert isinstance(result, AgentResponse)
    assert result.success is False
    assert "valid numeric values" in result.message


def test_negative_principal_does_not_invoke_tool():
    fake_client = FakeMCPClient()
    agent = AgentOrchestrator(client_factory=lambda: fake_client)

    result = asyncio.run(agent.process(
        "Calculate a loan payment with principal -10000, "
        "rate 5%, over 24 months."
    ))

    assert result.success is False
    assert "greater than zero" in result.message
    assert fake_client.calls == []


def test_negative_interest_rate_does_not_invoke_tool():
    fake_client = FakeMCPClient()
    agent = AgentOrchestrator(client_factory=lambda: fake_client)

    result = asyncio.run(agent.process(
        "Calculate a loan payment with principal 10000, "
        "rate -5%, over 24 months."
    ))

    assert result.success is False
    assert "cannot be negative" in result.message
    assert fake_client.calls == []



def test_ambiguous_calculation_intent_is_rejected():
    agent = AgentOrchestrator()

    result = agent.understand_request(
        "Calculate a loan payment and simple interest "
        "on principal 10000 at 5% for 2 years."
    )

    assert isinstance(result, AgentResponse)
    assert result.success is False
    assert "specify either" in result.message


def test_zero_loan_duration_is_rejected():
    agent = AgentOrchestrator()

    result = agent.understand_request(
        "Calculate a loan payment with principal 10000, "
        "rate 5%, over 0 months."
    )

    assert isinstance(result, AgentResponse)
    assert result.success is False
    assert "duration must be greater than zero" in result.message.lower()


def test_negative_loan_duration_is_rejected():

    agent = AgentOrchestrator()

    result = agent.understand_request(
        "Calculate a loan payment with principal 10000, "
        "rate 5%, over -24 months."
    )

    assert isinstance(result, AgentResponse)
    assert result.success is False
    assert "duration must be greater than zero" in result.message.lower()


def test_zero_simple_interest_duration_is_rejected():

    agent = AgentOrchestrator()

    result = agent.understand_request(
        "Calculate simple interest on principal 10000 "
        "at 5% for 0 years."
    )

    assert isinstance(result, AgentResponse)
    assert result.success is False
    assert "duration must be greater than zero" in result.message.lower()


def test_negative_simple_interest_duration_is_rejected():

    agent = AgentOrchestrator()

    result = agent.understand_request(
        "Calculate simple interest on principal 10000 "
        "at 5% for -2 years."
    )

    assert isinstance(result, AgentResponse)
    assert result.success is False
    assert "duration must be greater than zero" in result.message.lower()


def test_fractional_year_loan_duration_requires_whole_months():
    agent = AgentOrchestrator()

    result = agent.understand_request(
        "Calculate a loan payment with principal 10000, "
        "rate 5%, over 1.1 years."
    )

    assert isinstance(result, AgentResponse)
    assert result.success is False
    assert "months" in result.message


def test_negative_year_loan_duration_is_rejected():

    agent = AgentOrchestrator()

    result = agent.understand_request(
        "Calculate a loan payment with principal 10000, "
        "rate 5%, over -1 years."
    )

    assert isinstance(result, AgentResponse)
    assert result.success is False
    assert "months" in result.message or "duration" in result.message.lower()


def test_nan_rate_produces_valid_numeric_values_message():
    """A syntactically valid but semantically invalid rate (double decimal) → 'valid numeric values'."""
    agent = AgentOrchestrator()
    result = agent.understand_request(
        "Calculate a loan with principal 10000, rate 0.0.5%, 24 months."
    )
    assert isinstance(result, AgentResponse)
    assert result.success is False
    assert "valid numeric values" in result.message


def test_nan_principal_produces_valid_numeric_values_message():
    """A malformed thousands-separator in principal → 'valid numeric values', not 'missing'."""
    agent = AgentOrchestrator()
    result = agent.understand_request(
        "Calculate a loan with principal 10,00,0, rate 5%, 24 months."
    )
    assert isinstance(result, AgentResponse)
    assert result.success is False
    assert "valid numeric values" in result.message
    assert "missing" not in result.message.lower()
