"""Orchestration pipeline for analyzing supported COBOL programs."""

from dataclasses import dataclass
from pathlib import Path

from parser.lexer import tokenize
from parser.program import parse_program
from parser.copybook import parse_copybook
from parser.models import ProgramDefinition, CopybookDefinition

from analyzer.symbol_table import SymbolTable, build_symbol_table
from analyzer.semantic import validate_program
from analyzer.data_flow import StatementFlow, analyze_data_flow
from analyzer.dependencies import Dependency, build_dependency_graph
from analyzer.control_flow import ControlFlowNode, build_control_flow


class AnalysisPipelineError(Exception):
    """Raised when the analysis pipeline cannot resolve its inputs."""


@dataclass(frozen=True)
class AnalysisResult:
    """Complete result produced by the analysis pipeline."""

    program: ProgramDefinition
    copybooks: tuple[CopybookDefinition, ...]
    symbol_table: SymbolTable
    data_flow: tuple[StatementFlow, ...]
    dependencies: tuple[Dependency, ...]
    control_flow: tuple[ControlFlowNode, ...]


def _resolve_copybook_source(
    copybook_name: str,
    copybook_sources: dict[str, str],
) -> str:
    """Resolve a COPY reference against the supplied source mapping."""

    requested_name = Path(copybook_name).name.casefold()

    matches = [
        source
        for supplied_name, source in copybook_sources.items()
        if Path(supplied_name).name.casefold() == requested_name
    ]

    if not matches:
        raise AnalysisPipelineError(
            f"Copybook source not provided: {copybook_name}"
        )

    if len(matches) > 1:
        raise AnalysisPipelineError(
            f"Ambiguous copybook source: {copybook_name}"
        )

    return matches[0]


def analyze_program(
    program_source: str,
    copybook_sources: dict[str, str],
) -> AnalysisResult:
    """
    Run the complete analysis pipeline for a COBOL program.

    Args:
        program_source: Source code of the main COBOL program.
        copybook_sources: Mapping of copybook filenames to their source text.

    Returns:
        An AnalysisResult containing parsed and analyzed program information.
    """

    # 1. Lexical analysis
    tokens = tokenize(program_source)

    # 2. Program parsing
    program = parse_program(tokens)

    # 3. Copybook resolution and parsing
    copybooks = []

    for copybook_name in program.copybooks:
        source = _resolve_copybook_source(
            copybook_name,
            copybook_sources,
        )
        copybooks.append(parse_copybook(source))

    # 4. Symbol table construction
    symbol_table = build_symbol_table(
    copybooks,
    program.fields,
)

    # 5. Semantic validation
    validate_program(program, symbol_table)

    # 6. Data-flow analysis
    flows = analyze_data_flow(program, symbol_table)

    # 7. Variable dependency analysis
    dependencies = build_dependency_graph(flows)

    # 8. Structured control-flow analysis
    control_flow = build_control_flow(program)

    return AnalysisResult(
        program=program,
        copybooks=tuple(copybooks),
        symbol_table=symbol_table,
        data_flow=tuple(flows),
        dependencies=tuple(dependencies),
        control_flow=control_flow,
    )
