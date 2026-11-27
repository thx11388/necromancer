"""Safe analysis of uploaded COBOL source files."""

from pathlib import Path
from uuid import UUID

from analyzer.pipeline import AnalysisPipelineError, analyze_program
from analyzer.serialization import analysis_result_to_dict
from dashboard.upload_service import (
    ALLOWED_EXTENSIONS,
    UPLOAD_DIR,
    UploadValidationError,
    list_source_files,
    validate_source_file,
)
from parser.copybook import CopybookError
from parser.lexer import LexerError
from parser.program import ProgramParserError


class AnalysisServiceError(ValueError):
    """Raised when an uploaded source cannot be analyzed safely."""


def _read_uploaded_source(
    metadata: dict,
    upload_dir: Path,
) -> str:
    """Read a validated upload using its UUID-derived stored filename."""

    try:
        upload_id = str(UUID(metadata["upload_id"]))
    except (KeyError, ValueError, TypeError) as exc:
        raise AnalysisServiceError("Invalid upload metadata.") from exc

    extension = metadata.get("extension")
    original_filename = metadata.get("original_filename")

    if extension not in ALLOWED_EXTENSIONS:
        raise AnalysisServiceError("Unsupported uploaded source type.")

    if not isinstance(original_filename, str):
        raise AnalysisServiceError("Invalid uploaded filename metadata.")

    expected_filename = f"{upload_id}{extension}"

    if metadata.get("stored_filename") != expected_filename:
        raise AnalysisServiceError("Invalid stored filename metadata.")

    root = upload_dir.resolve()
    source_path = upload_dir / expected_filename

    try:
        resolved_path = source_path.resolve(strict=True)
    except OSError as exc:
        raise AnalysisServiceError("Uploaded source file is unavailable.") from exc

    # Reject symlinks or paths that resolve outside the upload directory.
    if resolved_path.parent != root or not resolved_path.is_file():
        raise AnalysisServiceError("Uploaded source path is invalid.")

    try:
        content = resolved_path.read_bytes()
        validate_source_file(original_filename, content)
        return content.decode("utf-8-sig")
    except (OSError, UploadValidationError, UnicodeDecodeError) as exc:
        raise AnalysisServiceError(
            f"Unable to read uploaded source: {exc}"
        ) from exc


def analyze_uploaded_program(
    upload_id: str,
    upload_dir: Path = UPLOAD_DIR,
) -> dict:
    """Analyze an uploaded COBOL program without compiling or executing it."""

    try:
        normalized_id = str(UUID(upload_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise AnalysisServiceError("Invalid upload ID.") from exc

    uploads = list_source_files(upload_dir=upload_dir)

    main_metadata = next(
        (
            item for item in uploads
            if item.get("upload_id") == normalized_id
        ),
        None,
    )

    if main_metadata is None:
        raise AnalysisServiceError("Uploaded source was not found.")

    if main_metadata.get("extension") not in {".cbl", ".cob"}:
        raise AnalysisServiceError(
            "Only .cbl and .cob files can be analyzed as programs."
        )

    program_source = _read_uploaded_source(main_metadata, upload_dir)

    # Build copybook sources exclusively from separately uploaded .cpy files.
    # Synthetic keys retain each upload's identity while Path.name allows the
    # existing pipeline to match the original copybook filename.
    copybook_sources = {}

    for metadata in uploads:
        if metadata.get("extension") != ".cpy":
            continue

        copybook_source = _read_uploaded_source(metadata, upload_dir)
        original_name = metadata["original_filename"]
        upload_key = metadata["upload_id"]

        copybook_sources[f"{upload_key}/{original_name}"] = copybook_source

        # Also support COPY references that omit the .cpy extension.
        copybook_stem = Path(original_name).stem
        copybook_sources[f"{upload_key}/{copybook_stem}"] = copybook_source

    try:
        result = analyze_program(
            program_source=program_source,
            copybook_sources=copybook_sources,
        )
    except (
        LexerError,
        ProgramParserError,
        CopybookError,
        AnalysisPipelineError,
    ) as exc:
        raise AnalysisServiceError(str(exc)) from exc

    return {
        "upload": {
            "upload_id": normalized_id,
            "original_filename": main_metadata["original_filename"],
            "extension": main_metadata["extension"],
        },
        "analysis": analysis_result_to_dict(result),
    }
