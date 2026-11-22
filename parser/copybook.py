
"""Parser for the supported numeric COBOL copybook subset."""

import re
from pathlib import Path

from parser.models import CopybookDefinition, FieldDefinition


GROUP_PATTERN = re.compile(
    r"^\s*(\d{2})\s+([A-Z][A-Z0-9-]*)\s*\.\s*$",
    re.IGNORECASE,
)

FIELD_PATTERN = re.compile(
    r"^\s*(\d{2})\s+([A-Z][A-Z0-9-]*)\s+PIC\s+"
    r"(S?9(?:\(\d+\))?(?:V9+(?:\(\d+\))?)?)\s*\.\s*$",
    re.IGNORECASE,
)

class CopybookError(Exception):
    """Raised when a copybook contains unsupported or invalid fields."""


def _count_digits(part: str) -> int:
    """Count numeric positions, expanding repetition notation."""
    total = 0

    for match in re.finditer(r"9(?:\((\d+)\))?", part):
        count = int(match.group(1)) if match.group(1) else 1
        total += count

    return total


def parse_copybook(source: str) -> CopybookDefinition:
    """Parse supported numeric fields from a COBOL copybook."""

    fields = []
    group_name = None

    for line_number, line in enumerate(source.splitlines(), start=1):
        stripped = line.strip()

        if not stripped or stripped.startswith("*>"):
            continue

        group_match = GROUP_PATTERN.fullmatch(line)

        if group_match:
            level = int(group_match.group(1))
            name = group_match.group(2).upper()

            if level != 1 or group_name is not None or fields:
                raise CopybookError(
                    f"Unsupported group declaration at line {line_number}: "
                    f"{stripped}"
                )

            group_name = name
            continue

        match = FIELD_PATTERN.fullmatch(line)

        if match is None:
            raise CopybookError(
                f"Unsupported or invalid declaration "
                f"at line {line_number}: {stripped}"
            )

        level = int(match.group(1))

        if level != 5 or group_name is None:
            raise CopybookError(
                f"Unsupported field level or missing group at line "
                f"{line_number}: {stripped}"
            )

        name = match.group(2).upper()
        picture = match.group(3).upper()

        integer_part, separator, fractional_part = picture.partition("V")

        digits = _count_digits(integer_part)
        scale = _count_digits(fractional_part) if separator else 0

        data_type = "DECIMAL" if scale > 0 else "INTEGER"

        fields.append(
            FieldDefinition(
                level=level,
                name=name,
                picture=picture,
                data_type=data_type,
                digits=digits + scale,
                scale=scale,
            )
        )

    if group_name is None:
        raise CopybookError("No level-01 group declaration found")

    if not fields:
        raise CopybookError("No supported numeric fields found")

    return CopybookDefinition(
        name=group_name,
        fields=fields,
    )




def parse_copybook_file(path: str | Path) -> CopybookDefinition:
    """Read and parse a copybook file."""
    source = Path(path).read_text(encoding="utf-8")
    return parse_copybook(source)
