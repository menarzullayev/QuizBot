"""Characterisation of the quiz creator's pure helpers (no Telegram calls)."""

from quizbot.modules.quiz.application.creator import (
    COUNT_REGEX,
    TOKEN_REGEX,
    QuestionItem,
    _validate_question,
)


def test_token_regex_extracts_start_token() -> None:
    m = TOKEN_REGEX.search("Quiz: https://t.me/QuizBot?start=abc123 ok")
    assert m is not None
    assert m.group(1) == "abc123"


def test_count_regex_extracts_question_count() -> None:
    m = COUNT_REGEX.search("testingizda hozirda 42 ta savol bor")
    assert m is not None
    assert m.group(1) == "42"


def test_validate_question_accepts_a_normal_question() -> None:
    q = QuestionItem(question="2+2?", options=["3", "4"], correct_index=1, source_block="1")
    assert _validate_question(q) == (True, None)


def test_validate_question_rejects_bad_correct_index() -> None:
    q = QuestionItem(question="2+2?", options=["3", "4"], correct_index=5, source_block="1")
    ok, reason = _validate_question(q)
    assert ok is False
    assert reason == "correct_index 5 out of range"
