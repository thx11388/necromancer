
"""A small, source-position-aware lexer for the supported COBOL subset."""

from dataclasses import dataclass
from enum import Enum, auto
import re


class TokenType(Enum):
    KEYWORD = auto()
    IDENTIFIER = auto()
    NUMBER = auto()
    PICTURE = auto()
    STRING = auto()
    OPERATOR = auto()
    PUNCTUATION = auto()


@dataclass(frozen=True)
class Token:
    type: TokenType
    value: str
    line: int
    column: int


KEYWORDS = {
    "IDENTIFICATION",
    "DIVISION",
    "PROGRAM-ID",
    "DATA",
    "WORKING-STORAGE",
    "SECTION",
    "PROCEDURE",
    "PIC",
    "COPY",
    "DISPLAY",
    "ACCEPT",
    "IF",
    "ELSE",
    "END-IF",
    "COMPUTE",
    "STOP",
    "RUN",
    "OR",
    "AND",
    "NOT",
}


# Supported numeric picture clauses for the current loan-system example.
PICTURE_PATTERN = re.compile(
    r"S?9(?:\(\d+\))?(?:V9+(?:\(\d+\))?)?",
    re.IGNORECASE,
)


TOKEN_PATTERN = re.compile(
    r"""
    (?P<WHITESPACE>\s+)
    |(?P<COMMENT>\*>[^\n]*)
    |(?P<STRING>"(?:[^"]|"")*"|'(?:[^']|'')*')
    |(?P<POWER>\*\*)
    |(?P<COMPARISON><=|>=|<>)
    |(?P<OPERATOR>[=<>+\-*/])
    |(?P<NUMBER>\d+(?:\.\d+)?)
    |(?P<IDENTIFIER>[A-Za-z][A-Za-z0-9-]*)
    |(?P<PUNCTUATION>[().,])
    """,
    re.VERBOSE,
)


class LexerError(Exception):
    """Raised when the lexer encounters unsupported input."""




def tokenize(source: str) -> list[Token]:
    """Convert COBOL source text into tokens with source locations."""

    tokens = []
    position = 0
    line = 1
    column = 1
    expect_picture = False

    while position < len(source):
        if expect_picture:
            # Skip whitespace between PIC and its picture clause.
            whitespace = re.match(r"\s+", source[position:])

            if whitespace:
                skipped = whitespace.group()
                newline_count = skipped.count("\n")

                if newline_count:
                    line += newline_count
                    column = len(skipped.rsplit("\n", 1)[-1]) + 1
                else:
                    column += len(skipped)

                position += len(skipped)

            match = PICTURE_PATTERN.match(source, position)
            kind = "PICTURE"

            if match is None:
                raise LexerError(
                    f"Expected a picture clause after PIC "
                    f"at line {line}, column {column}"
                )
        else:
            match = TOKEN_PATTERN.match(source, position)
            kind = match.lastgroup if match is not None else None

        if match is None:
            character = source[position]
            raise LexerError(
                f"Unexpected character {character!r} "
                f"at line {line}, column {column}"
            )

        value = match.group()

        if kind == "PICTURE":
            token_type = TokenType.PICTURE
            expect_picture = False
        elif kind in {"WHITESPACE", "COMMENT"}:
            token_type = None
        elif kind in {"POWER", "COMPARISON", "OPERATOR"}:
            token_type = TokenType.OPERATOR
        elif kind == "NUMBER":
            token_type = TokenType.NUMBER
        elif kind == "STRING":
            token_type = TokenType.STRING
        elif kind == "PUNCTUATION":
            token_type = TokenType.PUNCTUATION
        elif value.upper() in KEYWORDS:
            token_type = TokenType.KEYWORD
        else:
            token_type = TokenType.IDENTIFIER

        if token_type is not None:
            tokens.append(
                Token(
                    type=token_type,
                    value=value,
                    line=line,
                    column=column,
                )
            )

            if value.upper() == "PIC":
                expect_picture = True

        newline_count = value.count("\n")

        if newline_count:
            line += newline_count
            column = len(value.rsplit("\n", 1)[-1]) + 1
        else:
            column += len(value)

        position = match.end()

    if expect_picture:
        raise LexerError(
            f"Missing picture clause after PIC at line {line}, column {column}"
        )

    return tokens
