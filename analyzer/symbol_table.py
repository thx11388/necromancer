"""Symbol table for COBOL data declarations."""

from dataclasses import dataclass

from parser.models import CopybookDefinition, FieldDefinition


class SymbolTableError(Exception):
    """Raised when symbol declarations are invalid."""


@dataclass
class SymbolTable:
    """Registry of COBOL variables and their declarations."""

    fields: dict[str, FieldDefinition]

    def get(self, name: str) -> FieldDefinition | None:
        """Return a field by name, or None if it does not exist."""
        return self.fields.get(name.upper())

    def require(self, name: str) -> FieldDefinition:
        """Return a declared field or raise an error."""
        field = self.get(name)

        if field is None:
            raise SymbolTableError(
                f"Undeclared variable: {name}"
            )

        return field



def build_symbol_table(
    copybooks: list[CopybookDefinition],
    program_fields: list[FieldDefinition] | None = None,
) -> SymbolTable:
    """Build a unified symbol table from program and copybook fields."""

    symbols: dict[str, FieldDefinition] = {}

    all_fields = list(program_fields or [])

    for copybook in copybooks:
        all_fields.extend(copybook.fields)

    for field in all_fields:
        name = field.name.upper()

        if name in symbols:
            raise SymbolTableError(
                f"Duplicate variable declaration: {name}"
            )

        symbols[name] = field

    return SymbolTable(fields=symbols)
