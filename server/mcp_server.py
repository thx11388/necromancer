
"""MCP server exposing analyzed COBOL programs as dynamically generated tools."""

import inspect
import json
from pathlib import Path
from typing import Any
from server.config import (
    EXECUTABLE_PATH,
    INTERFACE_PATH,
    PROGRAM_CONFIGS,
    TOOL_DESCRIPTION,
    TOOL_NAME,
)
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.tools.base import Tool

from generator.specification import build_tool_specification
from runtime.invocation import invoke_tool


def load_interface(interface_path: Path) -> dict[str, Any]:
    """Load a serialized COBOL analysis interface."""

    if not interface_path.is_file():
        raise FileNotFoundError(
            f"Analysis interface not found: {interface_path}"
        )

    with interface_path.open(encoding="utf-8") as file:
        return json.load(file)


def _python_type(schema: dict[str, Any]) -> type:
    """Map a JSON Schema type to a Python annotation."""

    schema_type = schema.get("type")

    type_mapping = {
        "integer": int,
        "number": float,
        "string": str,
        "boolean": bool,
        "array": list[Any],
        "object": dict[str, Any],
    }

    return type_mapping.get(schema_type, Any)


def create_generated_tool(
    specification: dict[str, Any],
    executable_path: Path,
) -> Tool:
    """Create an MCP Tool dynamically from a COBOL tool specification."""

    input_schema = specification["input_schema"]
    properties = input_schema.get("properties", {})
    required = set(input_schema.get("required", []))

    parameters = []

    for parameter_name, parameter_schema in properties.items():
        if not parameter_name.isidentifier():
            raise ValueError(
                f"Invalid Python parameter name: {parameter_name}"
            )

        annotation = _python_type(parameter_schema)

        if parameter_name in required:
            default = inspect.Parameter.empty
        else:
            annotation = annotation | None
            default = None

        parameters.append(
            inspect.Parameter(
                parameter_name,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
                default=default,
                annotation=annotation,
            )
        )

    def generated_tool(**kwargs: Any) -> dict[str, Any]:
        """Execute the corresponding COBOL program."""

        return invoke_tool(
            executable_path=str(executable_path),
            tool_specification=specification,
            inputs=kwargs,
        )

    generated_tool.__name__ = specification["name"]
    generated_tool.__doc__ = specification["description"]

    generated_tool.__signature__ = inspect.Signature(
        parameters=parameters,
        return_annotation=dict[str, Any],
    )

    return Tool.from_function(
        generated_tool,
        name=specification["name"],
        description=specification["description"],
        structured_output=True,
    )


def create_mcp_server(
    interface_path: Path = INTERFACE_PATH,
    executable_path: Path = EXECUTABLE_PATH,
    program_configs: list[dict[str, Any]] | None = None,
) -> MCPServer:
    """Create an MCP server exposing one or more COBOL programs.

    Each program configuration must contain:
        interface_path
        executable_path
        tool_name
        description

    When program_configs is omitted, the original loan calculator
    configuration is used for backward compatibility.
    """

    if program_configs is None:
        program_configs = [
            {
                "interface_path": interface_path,
                "executable_path": executable_path,
                "tool_name": TOOL_NAME,
                "description": TOOL_DESCRIPTION,
            }
        ]

    if not program_configs:
        raise ValueError("At least one COBOL program must be configured.")

    tools = []
    registered_names = set()

    for config in program_configs:
        current_interface_path = Path(config["interface_path"])
        current_executable_path = Path(config["executable_path"])

        tool_name = config["tool_name"]
        description = config["description"]

        if tool_name in registered_names:
            raise ValueError(f"Duplicate MCP tool name: {tool_name}")

        if not current_executable_path.is_file():
            raise FileNotFoundError(
                f"COBOL executable not found: {current_executable_path}"
            )

        interface = load_interface(current_interface_path)

        specification = build_tool_specification(
            interface=interface,
            tool_name=tool_name,
            description=description,
        )

        generated_tool = create_generated_tool(
            specification=specification,
            executable_path=current_executable_path,
        )

        tools.append(generated_tool)
        registered_names.add(tool_name)

    return MCPServer(
        name="necromancer",
        title="Necromancer COBOL Bridge",
        description=(
            "Expose legacy COBOL business logic through the "
            "Model Context Protocol."
        ),
        instructions=(
            "Use the available tools to execute configured COBOL "
            "business operations. Only configured programs are exposed."
        ),
        tools=tools,
    )


def main() -> None:
    """Start the Necromancer MCP server over standard input/output."""

    server = create_mcp_server(
        program_configs=PROGRAM_CONFIGS
    )
    server.run(transport="stdio")

if __name__ == "__main__":
    main()
