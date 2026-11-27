"""Generate MCP tool specifications from uploaded COBOL programs."""

from generator.specification import (
    ToolSpecificationError,
    build_tool_specification,
)

from dashboard.analysis_service import (
    AnalysisServiceError,
    analyze_uploaded_program,
)
from dashboard.upload_service import UPLOAD_DIR


class ToolGenerationError(ValueError):
    """Raised when an MCP tool specification cannot be generated."""


def generate_uploaded_tool_specification(
    upload_id: str,
    tool_name: str,
    description: str,
    upload_dir=UPLOAD_DIR,
) -> dict:
    """Generate a specification without compiling or executing source."""

    if not isinstance(tool_name, str):
        raise ToolGenerationError("Tool name must be a string.")

    if not isinstance(description, str):
        raise ToolGenerationError("Description must be a string.")

    if not description.strip():
        raise ToolGenerationError("Tool description cannot be empty.")

    if len(description) > 500:
        raise ToolGenerationError(
            "Tool description cannot exceed 500 characters."
        )

    try:
        analysis_result = analyze_uploaded_program(
            upload_id=upload_id,
            upload_dir=upload_dir,
        )

        specification = build_tool_specification(
            interface=analysis_result["analysis"],
            tool_name=tool_name,
            description=description.strip(),
        )

    except (AnalysisServiceError, ToolSpecificationError) as exc:
        raise ToolGenerationError(str(exc)) from exc

    return {
        "upload": analysis_result["upload"],
        "specification": specification,
        "execution": "not_performed",
        "registration": "not_performed",
    }
