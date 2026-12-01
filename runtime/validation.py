"""Validate MCP tool inputs before executing a COBOL program."""

import math
from decimal import Decimal, InvalidOperation
from typing import Any


class InputValidationError(ValueError):
    """Raised when tool inputs do not match the generated schema."""


def _validate_cobol_numeric_value(
    name: str,
    value: int | float,
    property_schema: dict[str, Any],
) -> None:
    """Validate a numeric value against its unsigned COBOL PIC metadata."""

    digits = property_schema.get("x-cobol-digits")
    scale = property_schema.get("x-cobol-scale")

    if (
        type(digits) is not int
        or type(scale) is not int
        or digits < 1
        or scale < 0
        or scale > digits
    ):
        raise InputValidationError(
            f"Invalid COBOL numeric metadata for '{name}'"
        )

    try:
        numeric_value = Decimal(str(value))
    except InvalidOperation:
        raise InputValidationError(
            f"Invalid numeric value for '{name}'"
        ) from None

    integer_digits = digits - scale
    maximum = (
        Decimal(10) ** integer_digits
        - Decimal(1).scaleb(-scale)
    )

    if numeric_value < 0 or numeric_value > maximum:
        raise InputValidationError(
            f"Value for '{name}' is outside the COBOL PIC range "
            f"(0 to {maximum})"
        )

    scaled_value = numeric_value.scaleb(scale)

    if scaled_value != scaled_value.to_integral_value():
        raise InputValidationError(
            f"Value for '{name}' exceeds the COBOL PIC decimal precision "
            f"of {scale} fractional digits"
        )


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

        property_schema = properties[name]
        expected_type = property_schema["type"]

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

        _validate_cobol_numeric_value(
            name,
            value,
            property_schema,
        )

    return inputs
