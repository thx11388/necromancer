"""Integrate COBOL execution with structured output extraction."""

from typing import Any

from runtime.execution import execute_cobol_program
from runtime.output import extract_tool_outputs


def invoke_tool(
    executable_path: str,
    tool_specification: dict[str, Any],
    inputs: dict[str, Any],
    timeout: float = 5.0,
) -> dict[str, Any]:
    """Execute a COBOL tool and return its structured outputs."""

    stdout = execute_cobol_program(
        executable_path=executable_path,
        tool_specification=tool_specification,
        inputs=inputs,
        timeout=timeout,
    )

    return extract_tool_outputs(
        tool_specification=tool_specification,
        stdout=stdout,
    )
