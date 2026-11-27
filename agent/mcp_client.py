
"""Async MCP client for Necromancer's trusted tool server."""

import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class MCPToolError(RuntimeError):
    """Raised when an MCP tool call fails."""


class NecromancerMCPClient:
    """Connect to the configured Necromancer MCP server."""

    def __init__(self) -> None:
        self._session: ClientSession | None = None
        self._exit_stack = None

    async def __aenter__(self):
        from contextlib import AsyncExitStack

        self._exit_stack = AsyncExitStack()

        server_parameters = StdioServerParameters(
            command=sys.executable,
            args=["-m", "server.mcp_server"],
            cwd=str(PROJECT_ROOT),
        )

        read_stream, write_stream = await self._exit_stack.enter_async_context(
            stdio_client(server_parameters)
        )

        self._session = await self._exit_stack.enter_async_context(
            ClientSession(read_stream, write_stream)
        )

        await self._session.initialize()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        if self._exit_stack is not None:
            await self._exit_stack.aclose()
            self._exit_stack = None
            self._session = None

    def _require_session(self) -> ClientSession:
        if self._session is None:
            raise RuntimeError("MCP client is not connected.")
        return self._session

    async def discover_tools(self) -> list[dict[str, Any]]:
        """Discover tools exposed by the MCP server."""
        result = await self._require_session().list_tools()

        return [
            {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.input_schema,
                "output_schema": tool.output_schema,
            }
            for tool in result.tools
        ]

    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any],
    ) -> Any:
        """Invoke a discovered MCP tool and return its structured result."""
        result = await self._require_session().call_tool(
            name=name,
            arguments=arguments,
        )
        if result.is_error:
            messages = [
                item.text
                for item in result.content
                if getattr(item, "type", None) == "text"
            ]
            raise MCPToolError(
                "; ".join(messages) or f"MCP tool '{name}' failed."
            )

        if result.structured_content is not None:
            return result.structured_content

        return [
            item.text if getattr(item, "type", None) == "text" else item
            for item in result.content
        ]
