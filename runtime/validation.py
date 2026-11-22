"""Validate MCP tool inputs before executing a COBOL program."""

import math
from typing import Any


class InputValidationError(ValueError):
    """Raised when tool inputs do not match the generated schema."""


def validate_tool_inputs(
    tool_specification: dict[str, Any],
    inputs: Any,
) -> dict[str, Any]:
    """Validate inputs against a generated tool input schema."""

    if not isinstance(inputs, dict):
        raise InputValidationError(
            "Tool inputs must be a JSON object"
        )

    schema = tool_specification["input_schema"]
    properties = schema["properties"]
    required = schema["required"]

    missing = [
        name for name in required
        if name not in inputs
    ]

    if missing:
        raise InputValidationError(
            f"Missing required inputs: {', '.join(missing)}"
        )

    if schema.get("additionalProperties") is False:
        unexpected = [
            name for name in inputs
            if name not in properties
        ]

        if unexpected:
            raise InputValidationError(
                f"Unexpected inputs: {', '.join(unexpected)}"
            )

    for name, value in inputs.items():
        if name not in properties:
            continue

        expected_type = properties[name]["type"]

        if expected_type == "integer":
            valid = type(value) is int

        elif expected_type == "number":
            valid = (
                type(value) in (int, float)
                and (
                    type(value) is int
                    or math.isfinite(value)
                )
            )

        else:
            raise InputValidationError(
                f"Unsupported schema type for '{name}': "
                f"{expected_type}"
            )

        if not valid:
            raise InputValidationError(
                f"Invalid type for '{name}': expected "
                f"{expected_type}, got {type(value).__name__}"
            )

    return inputs
