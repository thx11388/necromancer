"""JSON serialization for COBOL analysis results."""

import json
from pathlib import Path
from typing import Any

from analyzer.pipeline import AnalysisResult
from analyzer.control_flow import ControlFlowNode


def _serialize_control_node(node: ControlFlowNode) -> dict[str, Any]:
    """Convert a control-flow node and its branches into a dictionary."""

    return {
        "kind": node.kind,
        "line": node.line,
        "operands": list(node.operands),
        "then_branch": [
            _serialize_control_node(child)
            for child in node.then_branch
        ],
        "else_branch": [
            _serialize_control_node(child)
            for child in node.else_branch
        ],
    }


def analysis_result_to_dict(
    result: AnalysisResult,
) -> dict[str, Any]:
    """Convert a complete analysis result into JSON-compatible data."""

    return {
        "schema_version": "1.0",
        "program": {
            "name": result.program.name,
            "copybooks": list(result.program.copybooks),
        },
        "copybooks": [
            {
                "name": copybook.name,
                "fields": [
                    {
                        "level": field.level,
                        "name": field.name,
                        "picture": field.picture,
                        "data_type": field.data_type,
                        "digits": field.digits,
                        "scale": field.scale,
                    }
                    for field in copybook.fields
                ],
            }
            for copybook in result.copybooks
        ],
        "symbols": [
            {
                "name": name,
                "level": field.level,
                "picture": field.picture,
                "data_type": field.data_type,
                "digits": field.digits,
                "scale": field.scale,
            }
            for name, field in sorted(result.symbol_table.fields.items())
        ],
        "data_flow": [
            {
                "kind": flow.kind,
                "line": flow.line,
                "reads": list(flow.reads),
                "writes": list(flow.writes),
                "operands": list(flow.operands),
            }
            for flow in result.data_flow
        ],
        "dependencies": [
            {
                "source": dependency.source,
                "target": dependency.target,
                "line": dependency.line,
            }
            for dependency in result.dependencies
        ],
        "control_flow": [
            _serialize_control_node(node)
            for node in result.control_flow
        ],
    }


def write_analysis_json(
    result: AnalysisResult,
    output_path: str | Path,
) -> Path:
    """Serialize an analysis result to a JSON file."""

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    data = analysis_result_to_dict(result)

    destination.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    return destination
