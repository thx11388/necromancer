"""Tests for the COBOL symbol table."""

import pytest

from parser.copybook import parse_copybook_file
from parser.models import CopybookDefinition
from analyzer.symbol_table import (
    SymbolTableError,
    build_symbol_table,
)


COPYBOOK_PATH = (
    "examples/loan_system/copybooks/LOAN-RECORD.cpy"
)


def test_build_symbol_table_from_loan_copybook():
    copybook = parse_copybook_file(COPYBOOK_PATH)

    table = build_symbol_table([copybook])

    assert len(table.fields) == 6
    assert "WS-PRINCIPAL" in table.fields
    assert "WS-MONTHLY-PAYMENT" in table.fields


def test_lookup_variable():
    copybook = parse_copybook_file(COPYBOOK_PATH)
    table = build_symbol_table([copybook])

    field = table.get("WS-PRINCIPAL")

    assert field is not None
    assert field.name == "WS-PRINCIPAL"
    assert field.digits == 11
    assert field.scale == 2


def test_lookup_is_case_insensitive():
    copybook = parse_copybook_file(COPYBOOK_PATH)
    table = build_symbol_table([copybook])

    assert table.get("ws-principal") is not None


def test_lookup_unknown_variable_returns_none():
    copybook = parse_copybook_file(COPYBOOK_PATH)
    table = build_symbol_table([copybook])

    assert table.get("WS-UNKNOWN") is None


def test_require_unknown_variable_raises_error():
    copybook = parse_copybook_file(COPYBOOK_PATH)
    table = build_symbol_table([copybook])

    with pytest.raises(
        SymbolTableError,
        match="Undeclared variable: WS-UNKNOWN",
    ):
        table.require("WS-UNKNOWN")


def test_duplicate_variable_declaration_is_rejected():
    copybook = parse_copybook_file(COPYBOOK_PATH)

    duplicate_copybook = CopybookDefinition(
        name="ANOTHER-RECORD",
        fields=copybook.fields,
    )

    with pytest.raises(
        SymbolTableError,
        match="Duplicate variable declaration",
    ):
        build_symbol_table([copybook, duplicate_copybook])
