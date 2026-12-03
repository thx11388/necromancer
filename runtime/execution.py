"""Execute compiled COBOL programs through a controlled subprocess."""

import math
import os
import subprocess
from pathlib import Path
from typing import Any

from runtime.validation import validate_tool_inputs

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class CobolExecutionError(RuntimeError):
    """Raised when a COBOL program cannot execute successfully."""


def execute_cobol_program(
    executable_path: str | Path,
    tool_specification: dict[str, Any],
    inputs: dict[str, Any],
    timeout: float = 5.0,
) -> str:
    """Validate inputs and execute an explicitly configured COBOL binary."""

    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise CobolExecutionError("Timeout must be a positive finite number")

    validated_inputs = validate_tool_inputs(
        tool_specification,
        inputs,
    )

    unresolved = Path(executable_path)
    if unresolved.is_symlink():
        raise CobolExecutionError(
            f"Symbolic links are not permitted as executables: {executable_path}"
        )

    executable = unresolved.resolve()

    try:
        executable.relative_to(PROJECT_ROOT)
    except ValueError:
        raise CobolExecutionError(
            f"Executable is outside the project root: {executable}"
        )

    if not executable.is_file():
        raise CobolExecutionError(
            f"Executable not found: {executable}"
        )

    if not os.access(executable, os.X_OK):
        raise CobolExecutionError(
            f"File is not executable: {executable}"
        )

    # The schema property order follows the COBOL ACCEPT order.
    input_values = [
        str(validated_inputs[name])
        for name in tool_specification["input_schema"]["properties"]
    ]

    stdin_data = "\n".join(input_values) + "\n"

    try:
        result = subprocess.run(
            [str(executable)],
            input=stdin_data,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
            shell=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise CobolExecutionError(
            f"COBOL execution exceeded timeout of {timeout} seconds"
        ) from exc
    except OSError as exc:
        raise CobolExecutionError(
            f"Could not start COBOL executable: {exc}"
        ) from exc

    if result.returncode != 0:
        raise CobolExecutionError(
            f"COBOL program exited with code {result.returncode}: "
            f"{result.stderr.strip()}"
        )

    return result.stdout
