"""Golden characterisation of the question parser on the owner's real .docx (0008.17).

The expected output was produced by the pre-refactor code and is frozen in golden/.
"""

import json
from pathlib import Path

from quizbot.modules.questions.application.parser import parse_docx

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = Path(__file__).parent / "golden" / "farmi2026_parsed.json"


def test_real_docx_parses_to_the_frozen_output() -> None:
    questions, stats = parse_docx(ROOT / "farmi2026.docx")

    expected = json.loads(GOLDEN.read_text(encoding="utf-8"))
    actual = {"questions": [q.to_json() for q in questions], "stats": stats}
    assert json.loads(json.dumps(actual, ensure_ascii=False, sort_keys=True)) == expected


def test_normalize_collapses_inner_whitespace() -> None:
    from quizbot.modules.questions.application.parser import _normalize

    assert _normalize("  Toshkent \t shahri ") == "Toshkent shahri"
