"""Tests for trusted MCP server configuration."""

import json
import pytest

from server import mcp_server
from server.config import PROGRAM_CONFIGS
from server.mcp_server import create_mcp_server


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


def test_rejects_empty_program_configs():
    with pytest.raises(ValueError, match="At least one COBOL program"):
        create_mcp_server(program_configs=[])


def test_rejects_duplicate_tool_names(tmp_path):
    # Interface JSON with enough ACCEPT/DISPLAY data for build_tool_specification
    # to succeed on the first config; the duplicate check fires on the second.
    iface = tmp_path / "iface.json"
    iface.write_text(
        json.dumps({
            "program": {"name": "P"},
            "symbols": [
                {
                    "name": "WS-INPUT",
                    "picture": "9(5)",
                    "data_type": "INTEGER",
                    "digits": 5,
                    "scale": 0,
                },
                {
                    "name": "WS-OUTPUT",
                    "picture": "9(5)",
                    "data_type": "INTEGER",
                    "digits": 5,
                    "scale": 0,
                },
            ],
            "data_flow": [
                {"kind": "ACCEPT", "writes": ["WS-INPUT"], "operands": []},
                {"kind": "DISPLAY", "reads": ["WS-OUTPUT"], "operands": ["WS-OUTPUT"]},
            ],
        }),
        encoding="utf-8",
    )
    exe = tmp_path / "prog"
    exe.write_bytes(b"")
    exe.chmod(0o755)
    cfg = {
        "interface_path": iface,
        "executable_path": exe,
        "tool_name": "my_tool",
        "description": "d",
    }
    with pytest.raises(ValueError, match="Duplicate MCP tool name"):
        create_mcp_server(program_configs=[cfg, cfg])


def test_rejects_executable_path_that_is_a_directory(tmp_path):
    iface = tmp_path / "iface.json"
    iface.write_text(
        '{"program": {"name": "P"}, "symbols": [], "data_flow": []}',
        encoding="utf-8",
    )
    with pytest.raises(FileNotFoundError, match="COBOL executable not found"):
        create_mcp_server(program_configs=[{
            "interface_path": iface,
            "executable_path": tmp_path,   # directory, not a file
            "tool_name": "my_tool",
            "description": "d",
        }])
