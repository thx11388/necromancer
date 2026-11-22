import pytest

from parser.lexer import tokenize
from parser.program import (
    parse_program,
    ProgramParserError,
    _find_procedure_division,
)
from parser.models import ProgramDefinition


def test_parse_loan_program_metadata():
    path = "examples/loan_system/loan_calculator.cbl"

    with open(path, encoding="utf-8") as file:
        source = file.read()

    program = parse_program(tokenize(source))

    assert isinstance(program, ProgramDefinition)
    assert program.name == "LOANCALC"
    assert program.copybooks == ["LOAN-RECORD.cpy"]
    assert len(program.statements) > 0
    assert program.statements[0].kind == "DISPLAY"


def test_reject_program_without_program_id():
    source = """
       IDENTIFICATION DIVISION.
       PROCEDURE DIVISION.
           STOP RUN.
    """

    with pytest.raises(ProgramParserError):
        parse_program(tokenize(source))


def test_parse_program_without_copybooks():
    source = """
       IDENTIFICATION DIVISION.
       PROGRAM-ID. SIMPLE.
       PROCEDURE DIVISION.
           STOP RUN.
    """

    program = parse_program(tokenize(source))

    assert program.name == "SIMPLE"
    assert program.copybooks == []


def test_find_procedure_division():
    source = """
       IDENTIFICATION DIVISION.
       PROGRAM-ID. SIMPLE.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       PROCEDURE DIVISION.
           STOP RUN.
    """

    tokens = tokenize(source)
    index = _find_procedure_division(tokens)

    assert tokens[index].value.upper() == "STOP"


def test_reject_missing_procedure_division():
    source = """
       IDENTIFICATION DIVISION.
       PROGRAM-ID. SIMPLE.
       DATA DIVISION.
    """

    tokens = tokenize(source)

    with pytest.raises(ProgramParserError):
        _find_procedure_division(tokens)


def test_parse_display_statement():
    from parser.program import _parse_simple_statement

    tokens = tokenize('DISPLAY "HELLO WORLD"')
    statement, next_index = _parse_simple_statement(tokens, 0)

    assert statement.kind == "DISPLAY"
    assert statement.operands == ['"HELLO WORLD"']
    assert next_index == len(tokens)


def test_parse_accept_statement():
    from parser.program import _parse_simple_statement

    tokens = tokenize("ACCEPT WS-PRINCIPAL")
    statement, next_index = _parse_simple_statement(tokens, 0)

    assert statement.kind == "ACCEPT"
    assert statement.operands == ["WS-PRINCIPAL"]
    assert next_index == len(tokens)


def test_parse_stop_run_statement():
    from parser.program import _parse_simple_statement

    tokens = tokenize("STOP RUN.")
    statement, next_index = _parse_simple_statement(tokens, 0)

    assert statement.kind == "STOP"
    assert statement.operands == []
    assert next_index == len(tokens)
def test_parse_display_with_multiple_operands():
    from parser.program import _parse_simple_statement

    tokens = tokenize(
        'DISPLAY "MONTHLY PAYMENT:" WS-MONTHLY-PAYMENT STOP RUN.'
    )

    statement, next_index = _parse_simple_statement(tokens, 0)

    assert statement.kind == "DISPLAY"
    assert statement.operands == [
        '"MONTHLY PAYMENT:"',
        "WS-MONTHLY-PAYMENT",
    ]
    assert tokens[next_index].value.upper() == "STOP"
def test_parse_compute_statement():
    from parser.program import _parse_simple_statement

    tokens = tokenize(
        "COMPUTE WS-MONTHLY-RATE = WS-ANNUAL-RATE / 1200"
    )

    statement, next_index = _parse_simple_statement(tokens, 0)

    assert statement.kind == "COMPUTE"
    assert statement.operands == [
        "WS-MONTHLY-RATE",
        "=",
        "WS-ANNUAL-RATE",
        "/",
        "1200",
    ]
    assert next_index == len(tokens)


def test_parse_compute_with_power_and_parentheses():
    from parser.program import _parse_simple_statement

    source = """
        COMPUTE WS-POWER =
            (1 + WS-MONTHLY-RATE) ** WS-MONTHS
    """

    tokens = tokenize(source)
    statement, next_index = _parse_simple_statement(tokens, 0)

    assert statement.kind == "COMPUTE"
    assert statement.operands == [
        "WS-POWER",
        "=",
        "(",
        "1",
        "+",
        "WS-MONTHLY-RATE",
        ")",
        "**",
        "WS-MONTHS",
    ]
    assert next_index == len(tokens)

def test_compute_stops_at_next_compute():
    from parser.program import _parse_simple_statement

    source = """
        COMPUTE WS-MONTHLY-RATE =
            WS-ANNUAL-RATE / 1200

        COMPUTE WS-POWER =
            (1 + WS-MONTHLY-RATE) ** WS-MONTHS
    """

    tokens = tokenize(source)

    first_statement, next_index = _parse_simple_statement(tokens, 0)

    assert first_statement.kind == "COMPUTE"
    assert first_statement.operands == [
        "WS-MONTHLY-RATE",
        "=",
        "WS-ANNUAL-RATE",
        "/",
        "1200",
    ]

    assert tokens[next_index].value.upper() == "COMPUTE"



def test_parse_if_statement():
    from parser.program import _parse_if_statement

    source = """
        IF WS-PRINCIPAL <= 0
            DISPLAY "INVALID"
            STOP RUN
        END-IF
    """

    tokens = tokenize(source)
    statement, next_index = _parse_if_statement(tokens, 0)

    assert statement.kind == "IF"
    assert statement.operands == [
        "WS-PRINCIPAL",
        "<=",
        "0",
    ]

    assert len(statement.body) == 2
    assert statement.body[0].kind == "DISPLAY"
    assert statement.body[1].kind == "STOP"

    assert statement.else_body == []
    assert next_index == len(tokens)


def test_parse_if_with_else():
    from parser.program import _parse_if_statement

    source = """
        IF WS-MONTHS = 0
            DISPLAY "INVALID"
        ELSE
            DISPLAY "VALID"
        END-IF
    """

    tokens = tokenize(source)
    statement, next_index = _parse_if_statement(tokens, 0)

    assert statement.kind == "IF"
    assert statement.operands == [
        "WS-MONTHS",
        "=",
        "0",
    ]

    assert len(statement.body) == 1
    assert statement.body[0].kind == "DISPLAY"

    assert len(statement.else_body) == 1
    assert statement.else_body[0].kind == "DISPLAY"

    assert next_index == len(tokens)


def test_parse_nested_if_statements():
    from parser.program import _parse_if_statement

    source = """
        IF WS-PRINCIPAL <= 0 OR WS-MONTHS <= 0
            DISPLAY "INVALID LOAN"
            STOP RUN
        END-IF

        IF WS-MONTHLY-RATE = 0
            COMPUTE WS-MONTHLY-PAYMENT =
                WS-PRINCIPAL / WS-MONTHS
        ELSE
            IF WS-MONTHS > 0
                COMPUTE WS-POWER =
                    (1 + WS-MONTHLY-RATE) ** WS-MONTHS
            END-IF
        END-IF
    """

    tokens = tokenize(source)

    first_if, index = _parse_if_statement(tokens, 0)

    assert first_if.kind == "IF"
    assert len(first_if.body) == 2
    assert first_if.body[0].kind == "DISPLAY"
    assert first_if.body[1].kind == "STOP"

    second_if, index = _parse_if_statement(tokens, index)

    assert second_if.kind == "IF"
    assert second_if.operands == [
        "WS-MONTHLY-RATE",
        "=",
        "0",
    ]

    assert len(second_if.body) == 1
    assert second_if.body[0].kind == "COMPUTE"

    assert len(second_if.else_body) == 1

    nested_if = second_if.else_body[0]

    assert nested_if.kind == "IF"
    assert nested_if.operands == [
        "WS-MONTHS",
        ">",
        "0",
    ]

    assert len(nested_if.body) == 1
    assert nested_if.body[0].kind == "COMPUTE"

    assert index == len(tokens)

def test_parse_complete_loan_program_ast():
    path = "examples/loan_system/loan_calculator.cbl"

    with open(path, encoding="utf-8") as file:
        source = file.read()

    program = parse_program(tokenize(source))

    assert program.name == "LOANCALC"
    assert program.copybooks == ["LOAN-RECORD.cpy"]

    # Verify top-level statements.
    assert len(program.statements) == 11

    kinds = [statement.kind for statement in program.statements]

    assert kinds == [
        "DISPLAY",
        "ACCEPT",
        "DISPLAY",
        "ACCEPT",
        "DISPLAY",
        "ACCEPT",
        "IF",
        "COMPUTE",
        "IF",
        "DISPLAY",
        "STOP",
    ]

    # Verify the first IF branch.
    first_if = program.statements[6]

    assert first_if.operands == [
        "WS-PRINCIPAL",
        "<=",
        "0",
        "OR",
        "WS-MONTHS",
        "<=",
        "0",
    ]

    assert [s.kind for s in first_if.body] == [
        "DISPLAY",
        "STOP",
    ]

    # Verify the second IF and its ELSE branch.
    second_if = program.statements[8]

    assert second_if.operands == [
        "WS-MONTHLY-RATE",
        "=",
        "0",
    ]

    assert [s.kind for s in second_if.body] == ["COMPUTE"]

    assert [s.kind for s in second_if.else_body] == [
        "COMPUTE",
        "COMPUTE",
    ]
