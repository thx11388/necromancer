
"""Configuration for the Necromancer MCP server."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Default configuration (backward compatibility).
INTERFACE_PATH = PROJECT_ROOT / "build" / "interface.json"
EXECUTABLE_PATH = (
    PROJECT_ROOT / "examples" / "loan_system" / "loan_calculator"
)

TOOL_NAME = "calculate_loan_payment"

TOOL_DESCRIPTION = (
    "Calculate the monthly payment for a loan using the "
    "legacy COBOL loan calculation program."
)

# All COBOL programs exposed by the production MCP server.
PROGRAM_CONFIGS = [
    {
        "interface_path": PROJECT_ROOT / "build" / "interface.json",
        "executable_path": (
            PROJECT_ROOT
            / "examples"
            / "loan_system"
            / "loan_calculator"
        ),
        "tool_name": "calculate_loan_payment",
        "description": (
            "Calculate the monthly payment for a loan using "
            "the legacy COBOL loan calculation program."
        ),
    },
    {
        "interface_path": (
            PROJECT_ROOT / "build" / "interest_interface.json"
        ),
        "executable_path": (
            PROJECT_ROOT
            / "examples"
            / "interest_system"
            / "simple_interest"
        ),
        "tool_name": "calculate_simple_interest",
        "description": (
            "Calculate simple interest and the total amount "
            "for a given principal, annual rate, and duration."
        ),
    },
]
