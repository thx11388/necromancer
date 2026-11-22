from pathlib import Path

import pytest

from analyzer.pipeline import (
    AnalysisPipelineError,
    analyze_program,
)


PROGRAM_PATH = Path("examples/loan_system/loan_calculator.cbl")
COPYBOOK_PATH = Path("examples/loan_system/copybooks/LOAN-RECORD.cpy")


def load_sources():
    return (
        PROGRAM_PATH.read_text(),
        COPYBOOK_PATH.read_text(),
    )


def test_pipeline_analyzes_loan_program():
    program_source, copybook_source = load_sources()

    result = analyze_program(
        program_source,
        {"LOAN-RECORD.cpy": copybook_source},
    )

    assert result.program.name == "LOANCALC"
    assert len(result.copybooks) == 1
    assert len(result.symbol_table.fields) == 6
    assert len(result.data_flow) == 16
    assert len(result.dependencies) == 8
    assert len(result.control_flow) == 11


def test_pipeline_resolves_copybook_case_insensitively():
    program_source, copybook_source = load_sources()

    result = analyze_program(
        program_source,
        {"loan-record.CPY": copybook_source},
    )

    assert result.program.name == "LOANCALC"
    assert len(result.copybooks) == 1


def test_pipeline_rejects_missing_copybook():
    program_source, _ = load_sources()

    with pytest.raises(
        AnalysisPipelineError,
        match="Copybook source not provided",
    ):
        analyze_program(program_source, {})
