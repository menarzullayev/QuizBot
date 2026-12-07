"""Smoke tests: every module imports and the shared constants keep their values."""

import importlib

import pytest

from quizbot.config import DATA_DIR, OUTPUT_DIR, PROJECT_ROOT, QUIZBOT_ID


@pytest.mark.parametrize(
    "module",
    [
        "quizbot.config",
        "quizbot.infrastructure.telegram",
        "quizbot.modules.questions.application.parser",
        "quizbot.modules.quiz.application.creator",
        "quizbot.modules.probe.application.step",
        "quizbot.modules.probe.application.probe_limit",
        "quizbot.modules.auth.application.auth",
    ],
)
def test_module_imports(module: str) -> None:
    assert importlib.import_module(module) is not None


def test_shared_constants() -> None:
    assert QUIZBOT_ID == 983000232
    assert DATA_DIR == PROJECT_ROOT / "data"
    assert OUTPUT_DIR == PROJECT_ROOT / "output"
