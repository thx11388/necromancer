"""Tests for serialization of COBOL analysis results."""

import json
from pathlib import Path

from analyzer.pipeline import analyze_program
from analyzer.serialization import (
    analysis_result_to_dict,
    write_analysis_json,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def build_loan_analysis():
    """Analyze the loan-calculator example."""

    program_path = (
        PROJECT_ROOT / "examples/loan_system/loan_calculator.cbl"
    )
    copybook_path = (
        PROJECT_ROOT
        / "examples/loan_system/copybooks/LOAN-RECORD.cpy"
    )

    return analyze_program(
        program_source=program_path.read_text(encoding="utf-8"),
        copybook_sources={
            copybook_path.name: copybook_path.read_text(encoding="utf-8")
        },
    )


def test_analysis_result_to_dict_preserves_structure():
    result = build_loan_analysis()

    data = analysis_result_to_dict(result)

    assert data["schema_version"] == "1.0"
    assert data["program"]["name"] == "LOANCALC"
    assert len(data["copybooks"]) == 1
    assert len(data["symbols"]) == 6
    assert len(data["data_flow"]) == 16
    assert len(data["dependencies"]) == 8
    assert len(data["control_flow"]) == 11


def test_serialization_preserves_dependencies_and_branches():
    result = build_loan_analysis()

    data = analysis_result_to_dict(result)

    monthly_rate_dependency = [
        dependency
        for dependency in data["dependencies"]
        if dependency["source"] == "WS-ANNUAL-RATE"
        and dependency["target"] == "WS-MONTHLY-RATE"
    ]

    assert len(monthly_rate_dependency) == 1

    conditional_nodes = [
        node
        for node in data["control_flow"]
        if node["kind"] == "IF"
    ]

    assert len(conditional_nodes) == 2

    zero_interest_branch = next(
        node
        for node in conditional_nodes
        if "WS-MONTHLY-RATE" in node["operands"]
    )

    assert len(zero_interest_branch["then_branch"]) == 1
    assert len(zero_interest_branch["else_branch"]) == 2


def test_write_analysis_json_creates_valid_file(tmp_path):
    result = build_loan_analysis()
    output_path = tmp_path / "build" / "interface.json"

    written_path = write_analysis_json(result, output_path)

    assert written_path.exists()

    data = json.loads(
        written_path.read_text(encoding="utf-8")
    )

    assert data["program"]["name"] == "LOANCALC"
    assert len(data["symbols"]) == 6
