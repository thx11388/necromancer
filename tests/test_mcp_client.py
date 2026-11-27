import asyncio

import pytest

from agent.mcp_client import MCPToolError, NecromancerMCPClient


def test_discover_trusted_mcp_tools():
    async def run():
        async with NecromancerMCPClient() as client:
            tools = await client.discover_tools()

            tools_by_name = {tool["name"]: tool for tool in tools}

            assert set(tools_by_name) == {
                "calculate_loan_payment",
                "calculate_simple_interest",
            }

            loan_schema = tools_by_name["calculate_loan_payment"]["input_schema"]
            assert set(loan_schema["required"]) == {
                "principal",
                "annual_rate",
                "months",
            }

            interest_schema = tools_by_name["calculate_simple_interest"]["input_schema"]
            assert set(interest_schema["required"]) == {
                "principal",
                "annual_rate",
                "years",
            }

    asyncio.run(run())


def test_call_trusted_loan_and_interest_tools():
    async def run():
        async with NecromancerMCPClient() as client:
            loan_result = await client.call_tool(
                "calculate_loan_payment",
                {
                    "principal": 10000,
                    "annual_rate": 5,
                    "months": 24,
                },
            )

            interest_result = await client.call_tool(
                "calculate_simple_interest",
                {
                    "principal": 10000,
                    "annual_rate": 5,
                    "years": 2,
                },
            )

            assert loan_result == {"monthly_payment": 438.71}
            assert interest_result == {
                "interest": 1000.0,
                "total_amount": 11000.0,
            }

    asyncio.run(run())


def test_unknown_tool_raises_mcp_tool_error():
    async def run():
        async with NecromancerMCPClient() as client:
            with pytest.raises(
                MCPToolError,
                match="Unknown tool",
            ):
                await client.call_tool("unknown_necromancer_tool", {})

    asyncio.run(run())


def test_client_rejects_calls_without_connection():
    async def run():
        client = NecromancerMCPClient()

        with pytest.raises(
            RuntimeError,
            match="MCP client is not connected",
        ):
            await client.discover_tools()

    asyncio.run(run())
