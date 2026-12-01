"""Tests for trusted MCP server configuration."""

from server import mcp_server
from server.config import PROGRAM_CONFIGS


def test_main_uses_only_trusted_program_configurations(monkeypatch):
    captured = {}

    class FakeServer:
        def run(self, transport):
            captured["transport"] = transport

    def fake_create_mcp_server(**kwargs):
        captured["program_configs"] = kwargs["program_configs"]
        return FakeServer()

    monkeypatch.setattr(
        mcp_server,
        "create_mcp_server",
        fake_create_mcp_server,
    )

    mcp_server.main()

    assert captured["program_configs"] is PROGRAM_CONFIGS
    assert captured["transport"] == "stdio"

    assert {
        config["tool_name"]
        for config in captured["program_configs"]
    } == {
        "calculate_loan_payment",
        "calculate_simple_interest",
    }
