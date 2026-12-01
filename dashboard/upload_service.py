"""Secure validation and storage for uploaded COBOL source files."""

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


PROJECT_ROOT = Path(__file__).resolve().parents[1]
UPLOAD_DIR = PROJECT_ROOT / "uploads" / "sources"

MAX_UPLOAD_SIZE = 1 * 1024 * 1024  # 1 MB

ALLOWED_EXTENSIONS = {".cbl", ".cob", ".cpy"}

MAX_FILENAME_LENGTH = 128
FILENAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class UploadValidationError(ValueError):
    """Raised when an uploaded source file fails validation."""


def validate_source_file(filename: str, content: bytes) -> str:
    """Validate a source filename and its contents."""

    if not isinstance(filename, str) or not filename:
        raise UploadValidationError("A filename is required.")

    if len(filename) > MAX_FILENAME_LENGTH:
        raise UploadValidationError("Filename is too long.")

    if "/" in filename or "\\" in filename:
        raise UploadValidationError("Path separators are not allowed.")

    if not FILENAME_PATTERN.fullmatch(filename):
        raise UploadValidationError("Filename contains invalid characters.")

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise UploadValidationError(
            "Unsupported file extension. Allowed: .cbl, .cob, .cpy."
        )

    if not isinstance(content, bytes):
        raise UploadValidationError("File content must be bytes.")

    if not content:
        raise UploadValidationError("Empty files are not allowed.")

    if len(content) > MAX_UPLOAD_SIZE:
        raise UploadValidationError("File exceeds the 1 MB size limit.")

    if b"\x00" in content:
        raise UploadValidationError(
            "Binary or NUL-containing files are not allowed."
        )

    try:
        content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise UploadValidationError(
            "Source file must contain valid UTF-8 text."
        ) from exc

    return extension


def store_source_file(
    filename: str,
    content: bytes,
    upload_dir: Path = UPLOAD_DIR,
) -> dict:
    """Validate and store source plus persistent JSON metadata."""

    extension = validate_source_file(filename, content)

    upload_dir.mkdir(parents=True, exist_ok=True)

    upload_id = str(uuid4())
    stored_filename = f"{upload_id}{extension}"

    source_path = upload_dir / stored_filename
    metadata_path = upload_dir / f"{upload_id}.json"

    metadata = {
        "upload_id": upload_id,
        "original_filename": filename,
        "stored_filename": stored_filename,
        "extension": extension,
        "size": len(content),
        "status": "stored",
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
    }

    # Create the source without overwriting an existing file.
    with source_path.open("xb") as uploaded_file:
        uploaded_file.write(content)

    try:
        # Exclusive creation prevents metadata overwrites too.
        with metadata_path.open("x", encoding="utf-8") as metadata_file:
            json.dump(metadata, metadata_file, indent=2)
            metadata_file.write("\n")
    except Exception:
        # Avoid leaving a source file without its metadata record.
        source_path.unlink(missing_ok=True)
        metadata_path.unlink(missing_ok=True)
        raise

    return metadata


def list_source_files(upload_dir: Path = UPLOAD_DIR) -> list[dict]:
    """Return valid upload metadata for source files that still exist."""

    if not upload_dir.is_dir():
        return []

    uploads = []

    for metadata_path in upload_dir.glob("*.json"):
        try:
            if metadata_path.is_symlink() or not metadata_path.is_file():
                continue

            with metadata_path.open("r", encoding="utf-8") as metadata_file:
                metadata = json.load(metadata_file)

            if not isinstance(metadata, dict):
                continue

            upload_id = metadata.get("upload_id")
            stored_filename = metadata.get("stored_filename")
            extension = metadata.get("extension")

            if not isinstance(upload_id, str):
                continue

            # UUID-derived filenames only; never trust arbitrary metadata paths.
            if metadata_path.stem != upload_id:
                continue

            if not isinstance(extension, str) or extension not in ALLOWED_EXTENSIONS:
                continue

            if stored_filename != f"{upload_id}{extension}":
                continue

            source_path = upload_dir / stored_filename

            if source_path.is_symlink() or not source_path.is_file():
                continue

            required_fields = (
                "original_filename",
                "size",
                "status",
                "uploaded_at",
            )

            if not all(field in metadata for field in required_fields):
                continue

            uploads.append(metadata)

        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            # Ignore malformed or unreadable metadata records.
            continue

    uploads.sort(
        key=lambda item: item.get("uploaded_at", ""),
        reverse=True,
    )

    return uploads
