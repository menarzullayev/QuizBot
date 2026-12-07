"""Characterisation tests for the question parser (behaviour as it is today)."""

from quizbot.modules.questions.application.parser import (
    _normalize,
    _strip_option,
    _strip_question,
    parse_block,
)

SEP = "= = = ="


def test_normalize_collapses_whitespace() -> None:
    assert _normalize("  a \t b  ") == "a b"


def test_strip_question_removes_number_prefix() -> None:
    assert _strip_question("253. Poytaxt qayer?") == "Poytaxt qayer?"


def test_strip_option_removes_trailing_punctuation() -> None:
    assert _strip_option("Toshkent;") == "Toshkent"


def test_parse_block_marks_correct_option_with_hash() -> None:
    block = "\n".join(
        ["253. Poytaxt qayer?", SEP, "Samarqand;", SEP, "#Toshkent;", SEP, "Buxoro.", SEP, "Xiva."]
    )

    parsed = parse_block(block, 1)

    assert parsed is not None
    assert parsed.question == "Poytaxt qayer?"
    assert parsed.options == ["Samarqand", "Toshkent", "Buxoro", "Xiva"]
    assert parsed.correct_index == 1


def test_parse_block_without_question_text_is_rejected() -> None:
    assert parse_block(f"{SEP}\nA;\n{SEP}\n#B;", 1) is None
