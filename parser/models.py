"""Data models for the supported COBOL subset."""


from dataclasses import dataclass, field

@dataclass(frozen=True)
class FieldDefinition:
    """An elementary COBOL data field."""

    level: int
    name: str
    picture: str
    data_type: str
    digits: int
    scale: int


@dataclass(frozen=True)
class CopybookDefinition:
    """A parsed COBOL copybook containing a group and its fields."""

    name: str
    fields: list[FieldDefinition]
@dataclass(frozen=True)
class ProgramDefinition:
    """A parsed COBOL program."""

    name: str
    copybooks: list[str]
    statements: list["Statement"]
    fields: list[FieldDefinition] = field(default_factory=list)


@dataclass(frozen=True)
class Statement:
    """A generic COBOL statement."""

    kind: str
    line: int
    operands: list[str]
    body: list["Statement"] | None = None
    else_body: list["Statement"] | None = None
