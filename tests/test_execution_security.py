"""Regression tests for path confinement (Finding 1) in execute_cobol_program."""
import subprocess
import sys

import pytest
from runtime.execution import (
    PROJECT_ROOT,
    CobolExecutionError,
    execute_cobol_program,
)

from generator.specification import build_tool_specification

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def loan_specification():
    interface = {
        "program": {"name": "LOANCALC"},
        "symbols": [
            {
                "name": "WS-PRINCIPAL",
                "data_type": "DECIMAL",
                "picture": "9(9)V99",
                "digits": 11,
                "scale": 2,
            },
            {
                "name": "WS-ANNUAL-RATE",
                "data_type": "DECIMAL",
                "picture": "9(2)V99",
                "digits": 4,
                "scale": 2,
            },
            {
                "name": "WS-MONTHS",
                "data_type": "INTEGER",
                "picture": "9(3)",
                "digits": 3,
                "scale": 0,
            },
            {
                "name": "WS-MONTHLY-PAYMENT",
                "data_type": "DECIMAL",
                "picture": "9(9)V99",
                "digits": 11,
                "scale": 2,
            },
        ],
        "data_flow": [
            {"kind": "ACCEPT", "writes": ["WS-PRINCIPAL"]},
            {"kind": "ACCEPT", "writes": ["WS-ANNUAL-RATE"]},
            {"kind": "ACCEPT", "writes": ["WS-MONTHS"]},
            {"kind": "DISPLAY", "reads": ["WS-MONTHLY-PAYMENT"]},
        ],
    }

    return build_tool_specification(
        interface,
        "calculate_loan_payment",
        "Calculate the monthly payment for a loan.",
    )


VALID_INPUTS = {"principal": 100000, "annual_rate": 5, "months": 240}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_rejects_executable_outside_project_root(tmp_path, loan_specification):
    """An executable that lives outside PROJECT_ROOT must be rejected.

    Validates: Requirements 1.1
    """
    # Create a file in tmp_path (which is outside the project root).
    fake_exe = tmp_path / "evil_program"
    fake_exe.write_bytes(b"")

    with pytest.raises(CobolExecutionError, match="outside the project root"):
        execute_cobol_program(str(fake_exe), loan_specification, VALID_INPUTS)


@pytest.mark.skipif(
    sys.platform == "win32",
    reason="symlinks require elevated privileges or Developer Mode on Windows",
)
def test_rejects_symlinked_executable(tmp_path, loan_specification):
    """A symbolic link passed as executable_path must be rejected before resolution.

    Validates: Requirements 1.2
    """
    # Point the symlink at the real loan calculator binary (which is a valid
    # file inside the project root), but the *link* itself sits outside.

    target = PROJECT_ROOT / "examples/loan_system/loan_calculator"
    link = tmp_path / "link_to_calculator"

    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("Cannot create symlinks on this platform/configuration")

    with pytest.raises(CobolExecutionError, match="Symbolic links"):
        execute_cobol_program(str(link), loan_specification, VALID_INPUTS)



def test_input_order_follows_spec_not_caller_dict(monkeypatch, loan_specification):
    """stdin_data must follow spec property order regardless of caller dict order.

    Supplying inputs in reverse key order (months, annual_rate, principal) must
    produce the same stdin lines as forward order: principal first, annual_rate
    second, months third.

    Validates: Requirements 2.2
    """
    captured = {}

    def fake_run(cmd, *, input, **kwargs):
        captured["stdin"] = input
        return subprocess.CompletedProcess(
            cmd, 0, stdout="MONTHLY PAYMENT:100.00\n", stderr=""
        )

    monkeypatch.setattr(subprocess, "run", fake_run)

    execute_cobol_program(
        "examples/loan_system/loan_calculator",
        loan_specification,
        # Deliberately reversed from spec property order.
        {"months": 12, "annual_rate": 5.0, "principal": 1000.0},
    )

    lines = captured["stdin"].splitlines()
    assert lines[0] == "1000.0", f"Expected principal first, got: {lines[0]!r}"
    assert lines[1] == "5.0",    f"Expected annual_rate second, got: {lines[1]!r}"
    assert lines[2] == "12",     f"Expected months third, got: {lines[2]!r}"
