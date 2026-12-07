"""Smoke tests: every module imports and the shared constants keep their values."""

import importlib

import pytest
from src.common import DATA_DIR, OUTPUT_DIR, PROJECT_ROOT, QUIZBOT_ID


@pytest.mark.parametrize(
    "module", ["src.auth", "src.common", "src.creator", "src.parser", "src.probe_limit", "src.step"]
)
def test_module_imports(module: str) -> None:
    assert importlib.import_module(module) is not None


def test_shared_constants() -> None:
    assert QUIZBOT_ID == 983000232
    assert DATA_DIR == PROJECT_ROOT / "data"
    assert OUTPUT_DIR == PROJECT_ROOT / "output"
