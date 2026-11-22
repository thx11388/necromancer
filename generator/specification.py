"""Build MCP tool specifications from COBOL analysis interfaces."""

import re
from typing import Any


class ToolSpecificationError(Exception):
    """Raised when a valid tool specification cannot be built."""


def _to_parameter_name(cobol_name: str) -> str:
    """Convert a COBOL field name into a Python-style parameter name."""

    name = cobol_name.upper()

    if name.startswith("WS-"):
        name = name[3:]

    return re.sub(r"[^A-Z0-9]+", "_", name).strip("_").lower()


def _build_parameter(field: dict[str, Any]) -> dict[str, Any]:
    """Convert a COBOL field declaration into a JSON Schema property."""

    data_type = field["data_type"]

    if data_type == "INTEGER":
        json_type = "integer"
    elif data_type == "DECIMAL":
        json_type = "number"
    else:
        raise ToolSpecificationError(
            f"Unsupported data type: {data_type}"
        )

    return {
        "type": json_type,
        "description": (
            f"COBOL field {field['name']} "
            f"(PIC {field['picture']})"
        ),
        "x-cobol-field": field["name"],
        "x-cobol-picture": field["picture"],
        "x-cobol-digits": field["digits"],
        "x-cobol-scale": field["scale"],
    }


def _extract_display_label(
    flow: dict[str, Any],
    field_name: str,
) -> str | None:
    """Extract the string label displayed before an output field."""

    operands = flow.get("operands", [])

    for index, operand in enumerate(operands):
        if operand.strip().upper() == field_name.upper():
            for previous in reversed(operands[:index]):
                previous = previous.strip()

                if (
                    len(previous) >= 2
                    and previous[0] in {"'", '"'}
                    and previous[-1] == previous[0]
                ):
                    return previous[1:-1].strip().rstrip(":").strip()

            break

    return None

def build_tool_specification(
    interface: dict[str, Any],
    tool_name: str,
    description: str,
) -> dict[str, Any]:
    """Build a tool specification from an analysis interface."""

    if not re.fullmatch(r"[a-z][a-z0-9_]*", tool_name):
        raise ToolSpecificationError(
            f"Invalid tool name: {tool_name}"
        )

    symbols = {
        symbol["name"]: symbol
        for symbol in interface["symbols"]
    }

    input_fields = []
    output_fields = []

    # Preserve the order in which COBOL ACCEPT statements occur.
    for flow in interface["data_flow"]:
        if flow["kind"] == "ACCEPT":
            for field_name in flow["writes"]:
                if field_name not in input_fields:
                    input_fields.append(field_name)

    # Extract variables explicitly displayed by the program.
    for flow in interface["data_flow"]:
        if flow["kind"] == "DISPLAY":
            for field_name in flow["reads"]:
                if field_name not in output_fields:
                    output_fields.append(field_name)

    if not input_fields:
        raise ToolSpecificationError(
            "No input fields found in ACCEPT statements"
        )

    if not output_fields:
        raise ToolSpecificationError(
            "No output fields found in DISPLAY statements"
        )

    properties = {}
    required = []

    for field_name in input_fields:
        if field_name not in symbols:
            raise ToolSpecificationError(
                f"Input field not declared: {field_name}"
            )

        parameter_name = _to_parameter_name(field_name)

        if parameter_name in properties:
            raise ToolSpecificationError(
                f"Duplicate parameter name: {parameter_name}"
            )

        properties[parameter_name] = _build_parameter(
            symbols[field_name]
        )
        required.append(parameter_name)

    outputs = []

    for field_name in output_fields:
        if field_name not in symbols:
            raise ToolSpecificationError(
                f"Output field not declared: {field_name}"
            )

    outputs = []

    for field_name in output_fields:
        if field_name not in symbols:
            raise ToolSpecificationError(
                f"Output field not declared: {field_name}"
            )

        output = {
            "name": _to_parameter_name(field_name),
            "cobol_field": field_name,
            "schema": _build_parameter(symbols[field_name]),
        }

        # Find the DISPLAY statement corresponding to this field.
        for flow in interface["data_flow"]:
            if (
                flow["kind"] == "DISPLAY"
                and field_name in flow["reads"]
            ):
                display_label = _extract_display_label(
                    flow,
                    field_name,
                )

                if display_label:
                    output["display_label"] = display_label

                break

        outputs.append(output)



    return {
        "name": tool_name,
        "description": description,
        "program": interface["program"]["name"],
        "input_schema": {
            "type": "object",
            "properties": properties,
            "required": required,
            "additionalProperties": False,
        },
        "outputs": outputs,
    }
