
from parser.lexer import tokenize, TokenType


def test_loan_copybook_picture_clauses():
    source = """
       01 LOAN-RECORD.
          05 WS-PRINCIPAL PIC 9(9)V99.
          05 WS-ANNUAL-RATE PIC 9(2)V99.
          05 WS-MONTHS PIC 9(3).
          05 WS-MONTHLY-RATE PIC 9V9(8).
          05 WS-POWER PIC 9V9(12).
          05 WS-MONTHLY-PAYMENT PIC 9(9)V99.
    """

    tokens = tokenize(source)

    pictures = [
        token.value
        for token in tokens
        if token.type == TokenType.PICTURE
    ]

    assert pictures == [
        "9(9)V99",
        "9(2)V99",
        "9(3)",
        "9V9(8)",
        "9V9(12)",
        "9(9)V99",
    ]


def test_pic_is_keyword():
    tokens = tokenize("05 WS-PRINCIPAL PIC 9(9)V99.")

    pic_tokens = [
        token for token in tokens if token.value.upper() == "PIC"
    ]

    assert len(pic_tokens) == 1
    assert pic_tokens[0].type == TokenType.KEYWORD


def test_picture_clause_is_single_token():
    tokens = tokenize("05 WS-PRINCIPAL PIC 9(9)V99.")

    picture_tokens = [
        token for token in tokens if token.type == TokenType.PICTURE
    ]

    assert len(picture_tokens) == 1
    assert picture_tokens[0].value == "9(9)V99"
