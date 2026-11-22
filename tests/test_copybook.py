import pytest

from parser.copybook import CopybookError, parse_copybook_file, parse_copybook
from parser.models import CopybookDefinition


def test_parse_loan_copybook():
    copybook = parse_copybook_file(
        "examples/loan_system/copybooks/LOAN-RECORD.cpy"
    )

    assert isinstance(copybook, CopybookDefinition)
    assert copybook.name == "LOAN-RECORD"
    assert len(copybook.fields) == 6

    principal = copybook.fields[0]

    assert principal.name == "WS-PRINCIPAL"
    assert principal.picture == "9(9)V99"
    assert principal.data_type == "DECIMAL"
    assert principal.digits == 11
    assert principal.scale == 2

    months = copybook.fields[2]

    assert months.name == "WS-MONTHS"
    assert months.data_type == "INTEGER"
    assert months.digits == 3
    assert months.scale == 0


def test_reject_copybook_without_group():
    source = "05 WS-MONTHS PIC 9(3)."

    with pytest.raises(CopybookError):
        parse_copybook(source)


def test_reject_unsupported_picture():
    source = """
       01 LOAN-RECORD.
          05 WS-NAME PIC X(20).
    """

    with pytest.raises(CopybookError):
        parse_copybook(source)
