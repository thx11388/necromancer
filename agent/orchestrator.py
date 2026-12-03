
"""Deterministic agent orchestration for Necromancer."""

import math
import re
from dataclasses import dataclass
from typing import Any

from agent.mcp_client import NecromancerMCPClient


@dataclass
class AgentResponse:
    """Result returned by the Necromancer agent."""

    success: bool
    message: str
    tool_name: str | None = None
    tool_result: dict[str, Any] | None = None


class AgentOrchestrator:
    """Recognize supported requests and invoke trusted MCP tools."""

    def __init__(self, client_factory=NecromancerMCPClient):
        self.client_factory = client_factory

    @staticmethod
    def _extract_number(pattern: str, request: str) -> float | None:
        match = re.search(pattern, request, re.IGNORECASE)

        if not match:
            return None

        token = match.group(1)

        # Remove sentence punctuation only when it follows the number.
        if token.endswith(","):
            token = token[:-1]

        if not re.fullmatch(
            r"[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?",
            token,
        ):
            return math.nan

        return float(token.replace(",", ""))

    @staticmethod
    def _extract_integer(pattern: str, request: str) -> int | None:
        match = re.search(pattern, request, re.IGNORECASE)

        if not match:
            return None

        return int(match.group(1))

    def understand_request(
        self,
        request: str,
    ) -> tuple[str, dict[str, Any]] | AgentResponse:
        """Identify intent and extract parameters."""

        if not isinstance(request, str) or not request.strip():
            return AgentResponse(
                success=False,
                message="Please provide a calculation request.",
            )

        normalized = request.lower()

        principal = self._extract_number(
            r"\bprincipal\b\s*(?:of|is|:)?\s*\$?\s*([+-]?[\d,]+(?:\.\d+)?)",
            request,
        )

        if principal is None:
            principal = self._extract_number(
                r"\bloan amount\b\s*(?:of|is|:)?\s*\$?\s*([+-]?[\d,]+(?:\.\d+)?)",
                request,
            )

        rate = self._extract_number(
            r"\b(?:annual rate|interest rate|rate)\b"
            r"\s*(?:of|is|:)?\s*([+-]?[\d.]+)\s*%?",
            request,
        )

        if rate is None:
            rate = self._extract_number(
                r"\b([+-]?[\d.]+)\s*%",
                request,
            )

        loan_intent = any(
            word in normalized
            for word in ("loan", "monthly payment", "installment")
        )
        interest_intent = any(
            phrase in normalized
            for phrase in ("simple interest", "interest calculation")
        )

        if loan_intent and interest_intent:
            return AgentResponse(
                success=False,
                message="Please specify either a loan payment or a simple-interest calculation, not both.",
            )

        if loan_intent:
            tool_name = "calculate_loan_payment"

            months = self._extract_integer(
                r"(?<![\w.])([+-]?\d+)\s*months?\b",
                request,
            )

            if months is None:
                years = self._extract_number(
                    r"(?<![\w.])([+-]?\d+(?:\.\d+)?)\s*years?\b",
                    request,
                )
                if years is not None and (years * 12).is_integer():
                    months = int(years * 12)

            required = {
                "principal": principal,
                "annual_rate": rate,
                "months": months,
            }

        elif interest_intent:
            tool_name = "calculate_simple_interest"

            years = self._extract_integer(
                r"(?<![\w.])([+-]?\d+)\s*years?\b",
                request,
            )

            required = {
                "principal": principal,
                "annual_rate": rate,
                "years": years,
            }

        else:
            return AgentResponse(
                success=False,
                message=(
                    "I can currently handle loan payment and "
                    "simple-interest calculations."
                ),
            )

        nan_fields = [
            name for name, value in required.items()
            if isinstance(value, float) and math.isnan(value)
        ]
        if nan_fields:
            return AgentResponse(
                success=False,
                message="Please provide valid numeric values.",
                tool_name=tool_name,
            )

        missing = [
            name for name, value in required.items()
            if value is None
        ]

        if missing:
            return AgentResponse(
                success=False,
                message=(
                    "I need the following information: "
                    + ", ".join(missing)
                    + "."
                ),
                tool_name=tool_name,
            )

        if not all(
            math.isfinite(value)
            for value in (principal, rate)
        ):
            return AgentResponse(
                success=False,
                message="Please provide valid numeric values.",
                tool_name=tool_name,
            )

        if principal <= 0:
            return AgentResponse(
                success=False,
                message="Principal must be greater than zero.",
            )

        if rate < 0:
            return AgentResponse(
                success=False,
                message="Annual interest rate cannot be negative.",
            )

        if tool_name == "calculate_loan_payment" and months <= 0:
            return AgentResponse(
                success=False,
                message="Loan duration must be greater than zero.",
            )

        if tool_name == "calculate_simple_interest" and years <= 0:
            return AgentResponse(
                success=False,
                message="Duration must be greater than zero.",
            )

        return tool_name, required

    async def process(self, request: str) -> AgentResponse:
        """Understand a request and execute its trusted MCP tool."""

        interpretation = self.understand_request(request)

        if isinstance(interpretation, AgentResponse):
            return interpretation

        tool_name, arguments = interpretation

        try:
            async with self.client_factory() as client:
                available_tools = await client.discover_tools()

                tool_names = {
                    tool["name"] for tool in available_tools
                }

                if tool_name not in tool_names:
                    return AgentResponse(
                        success=False,
                        message=f"Required MCP tool is unavailable: {tool_name}.",
                        tool_name=tool_name,
                    )

                result = await client.call_tool(
                    tool_name,
                    arguments,
                )

            if not isinstance(result, dict):
                return AgentResponse(
                    success=False,
                    message="The MCP tool returned an unexpected result format.",
                    tool_name=tool_name,
                )

            formatted_result = ", ".join(
                f"{key}: {value}"
                for key, value in result.items()
            )

            return AgentResponse(
                success=True,
                message=f"Calculation completed successfully. {formatted_result}",
                tool_name=tool_name,
                tool_result=result,
            )

        except Exception as exc:
            return AgentResponse(
                success=False,
                message=f"Tool execution failed: {exc}",
                tool_name=tool_name,
            )
