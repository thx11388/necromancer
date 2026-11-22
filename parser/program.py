"""Parser for COBOL program structure."""
import re

from parser.models import ProgramDefinition, Statement, FieldDefinition
from parser.lexer import Token, TokenType



class ProgramParserError(Exception):
    """Raised when a COBOL program has invalid structure."""
def _find_procedure_division(tokens: list[Token]) -> int:
    """Find the first token after PROCEDURE DIVISION."""


    for index in range(len(tokens) - 2):
        if (
            tokens[index].value.upper() == "PROCEDURE"
            and tokens[index + 1].value.upper() == "DIVISION"
            and tokens[index + 2].value == "."
        ):
            return index + 3

    raise ProgramParserError("Missing PROCEDURE DIVISION")
SIMPLE_STATEMENT_STARTERS = {
    "DISPLAY",
    "ACCEPT",
    "IF",
    "COMPUTE",
    "STOP",
    "ELSE",
    "END-IF",
}


def _parse_simple_statement(
    tokens: list[Token],
    index: int,
) -> tuple[Statement, int]:
    """Parse one DISPLAY, ACCEPT, or STOP RUN statement."""

    if index >= len(tokens):
        raise ProgramParserError("Unexpected end of procedure")

    token = tokens[index]
    keyword = token.value.upper()

    if keyword == "DISPLAY":
        operands = []
        next_index = index + 1

        while next_index < len(tokens):
            current = tokens[next_index]

            if (
                current.type == TokenType.KEYWORD
                and current.value.upper() in SIMPLE_STATEMENT_STARTERS
            ):
                break

            operands.append(current.value)
            next_index += 1

        if not operands:
            raise ProgramParserError(
                f"DISPLAY has no operands at line {token.line}"
            )

        return (
            Statement(
                kind="DISPLAY",
                line=token.line,
                operands=operands,
            ),
            next_index,
        )

    if keyword == "ACCEPT":
        if index + 1 >= len(tokens):
            raise ProgramParserError(
                f"ACCEPT has no target at line {token.line}"
            )

        target = tokens[index + 1]

        if target.type != TokenType.IDENTIFIER:
            raise ProgramParserError(
                f"Invalid ACCEPT target at line {token.line}"
            )

        return (
            Statement(
                kind="ACCEPT",
                line=token.line,
                operands=[target.value],
            ),
            index + 2,
        )
    if keyword == "COMPUTE":
        if index + 2 >= len(tokens):
            raise ProgramParserError(
                f"Incomplete COMPUTE statement at line {token.line}"
            )

        target = tokens[index + 1]
        assignment_operator = tokens[index + 2]

        if target.type != TokenType.IDENTIFIER:
            raise ProgramParserError(
                f"Invalid COMPUTE target at line {token.line}"
            )

        if assignment_operator.value != "=":
            raise ProgramParserError(
                f"Expected '=' in COMPUTE statement at line {token.line}"
            )

        operands = [
            target.value,
            assignment_operator.value,
        ]

        next_index = index + 3

        while next_index < len(tokens):
            current = tokens[next_index]

            if (
                current.type == TokenType.KEYWORD
                and current.value.upper() in SIMPLE_STATEMENT_STARTERS
            ):
                break

            operands.append(current.value)
            next_index += 1

        if len(operands) == 2:
            raise ProgramParserError(
                f"COMPUTE expression is empty at line {token.line}"
            )

        return (
            Statement(
                kind="COMPUTE",
                line=token.line,
                operands=operands,
            ),
            next_index,
        )

    if keyword == "STOP":
        if (
            index + 1 >= len(tokens)
            or tokens[index + 1].value.upper() != "RUN"
        ):
            raise ProgramParserError(
                f"Expected RUN after STOP at line {token.line}"
            )

        next_index = index + 2

        if (
            next_index < len(tokens)
            and tokens[next_index].value == "."
        ):
            next_index += 1

        return (
            Statement(
                kind="STOP",
                line=token.line,
                operands=[],
            ),
            next_index,
        )

    raise ProgramParserError(
        f"Unsupported simple statement {keyword!r} "
        f"at line {token.line}"
    )


def _parse_statement_sequence(
    tokens: list[Token],
    index: int,
    terminators: set[str],
) -> tuple[list[Statement], int]:
    """Parse statements until one of the specified terminators."""

    statements = []

    while index < len(tokens):
        keyword = tokens[index].value.upper()

        if keyword in terminators:
            break

        if keyword == "IF":
            statement, index = _parse_if_statement(tokens, index)
        else:
            statement, index = _parse_simple_statement(tokens, index)

        statements.append(statement)

    return statements, index


def _parse_if_statement(
    tokens: list[Token],
    index: int,
) -> tuple[Statement, int]:
    """Parse an IF statement with optional ELSE branch."""

    if index >= len(tokens) or tokens[index].value.upper() != "IF":
        raise ProgramParserError("Expected IF statement")

    token = tokens[index]
    condition = []
    index += 1

    # Read the condition until the first executable statement.
    while index < len(tokens):
        current = tokens[index]

        if (
            current.type == TokenType.KEYWORD
            and current.value.upper() in {
                "DISPLAY",
                "ACCEPT",
                "COMPUTE",
                "STOP",
                "IF",
            }
        ):
            break

        condition.append(current.value)
        index += 1

    if not condition:
        raise ProgramParserError(
            f"Empty IF condition at line {token.line}"
        )

    # Parse the IF branch.
    body, index = _parse_statement_sequence(
        tokens,
        index,
        {"ELSE", "END-IF"},
    )

    if index >= len(tokens):
        raise ProgramParserError(
            f"Missing END-IF for IF at line {token.line}"
        )

    else_body = []

    if tokens[index].value.upper() == "ELSE":
        index += 1

        else_body, index = _parse_statement_sequence(
            tokens,
            index,
            {"END-IF"},
        )

    if (
        index >= len(tokens)
        or tokens[index].value.upper() != "END-IF"
    ):
        raise ProgramParserError(
            f"Missing END-IF for IF at line {token.line}"
        )

    index += 1

    return (
        Statement(
            kind="IF",
            line=token.line,
            operands=condition,
            body=body,
            else_body=else_body,
        ),
        index,
    )



def _count_picture_digits(part: str) -> int:
    """Count numeric positions, expanding repetition notation."""
    total = 0

    for match in re.finditer(r"9(?:\((\d+)\))?", part):
        count = int(match.group(1)) if match.group(1) else 1
        total += count

    return total


def _parse_working_storage_fields(
    tokens: list[Token],
) -> list[FieldDefinition]:
    """Parse supported elementary level-01 WORKING-STORAGE fields."""

    fields = []
    start = None

    for index in range(len(tokens) - 2):
        if (
            tokens[index].value.upper() == "WORKING-STORAGE"
            and tokens[index + 1].value.upper() == "SECTION"
            and tokens[index + 2].value == "."
        ):
            start = index + 3
            break

    if start is None:
        return fields

    index = start

    while index < len(tokens):
        if tokens[index].value.upper() == "PROCEDURE":
            break

        if tokens[index].value != "01":
            index += 1
            continue

        declaration = tokens[index]

        if index + 4 >= len(tokens):
            raise ProgramParserError(
                f"Incomplete WORKING-STORAGE declaration "
                f"at line {declaration.line}"
            )

        name_token = tokens[index + 1]
        pic_token = tokens[index + 2]
        picture_token = tokens[index + 3]
        period_token = tokens[index + 4]

        if (
            name_token.type != TokenType.IDENTIFIER
            or pic_token.value.upper() != "PIC"
            or picture_token.type != TokenType.PICTURE
            or period_token.value != "."
        ):
            raise ProgramParserError(
                f"Unsupported WORKING-STORAGE declaration "
                f"at line {declaration.line}"
            )

        picture = picture_token.value.upper()
        integer_part, separator, fractional_part = picture.partition("V")

        digits = _count_picture_digits(integer_part)
        scale = (
            _count_picture_digits(fractional_part)
            if separator
            else 0
        )

        fields.append(
            FieldDefinition(
                level=1,
                name=name_token.value.upper(),
                picture=picture,
                data_type="DECIMAL" if scale > 0 else "INTEGER",
                digits=digits + scale,
                scale=scale,
            )
        )

        index += 5

    return fields

def parse_program(tokens: list[Token]) -> ProgramDefinition:
    """Extract program identity and copybook dependencies."""

    program_name = None
    copybooks = []

    index = 0

    while index < len(tokens):
        token = tokens[index]
        value = token.value.upper()

        if value == "PROGRAM-ID":
            if index + 2 >= len(tokens):
                raise ProgramParserError(
                    "Incomplete PROGRAM-ID declaration"
                )

            if tokens[index + 1].value != ".":
                raise ProgramParserError(
                    "Expected period after PROGRAM-ID"
                )

            program_name = tokens[index + 2].value.upper()
            index += 3
            continue

        if value == "COPY":
            if index + 1 >= len(tokens):
                raise ProgramParserError(
                    "Missing copybook name after COPY"
                )

            copybook_token = tokens[index + 1]

            if copybook_token.type not in {
                TokenType.STRING,
                TokenType.IDENTIFIER,
            }:
                raise ProgramParserError(
                    "Invalid copybook name"
                )

            copybook_name = copybook_token.value.strip("\"'")
            copybooks.append(copybook_name)
            index += 2
            continue

        index += 1

    if program_name is None:
        raise ProgramParserError("Missing PROGRAM-ID declaration")

    procedure_start = _find_procedure_division(tokens)

    statements, next_index = _parse_statement_sequence(
        tokens,
        procedure_start,
        set(),
    )

    if next_index != len(tokens):
        token = tokens[next_index]
        raise ProgramParserError(
            f"Unexpected token {token.value!r} "
            f"at line {token.line}"
        )
    fields = _parse_working_storage_fields(tokens)
    return ProgramDefinition(
        name=program_name,
        copybooks=copybooks,
        statements=statements,
        fields=fields,
    )
