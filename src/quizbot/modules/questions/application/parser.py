"""Parse farmi2026.docx into structured quiz questions.

The .docx format (per ++++ separator):
    [optional number].Question text?
    = = = =
    option text;
    = = = =
    #correct option;       <- `#` (sometimes `#*`) marks correct
    = = = =
    another option.
    ++++

Quirks observed:
  - Some questions are prefixed with a number like "253." or "1" (no dot)
  - Some questions span multiple lines (only first line is the question)
  - Some blocks have `# correct` on the SAME line as the question
    (no = separator before it)
  - Trailing `;` or `.` on options should be stripped
  - Separator lines vary: "= = = =", "= = = = ", " = = = = ", etc.

Outputs:
  - data/parsed_questions.json — list of {question, options, correct_index, source_block}
  - prints a stats report on stderr
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from quizbot.config import DATA_DIR, PROJECT_ROOT
from quizbot.infrastructure.observability.cli import run_cli

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

SEP_LINE = re.compile(r"^[\s=]*=+[\s=]*$")
LEADING_NUMBER = re.compile(r"^\s*\d+\s*[\.\)]\s+")
HASH_MARK = re.compile(r"^\s*[#\*]\s*\*?\s*")
TRAILING_PUNCT = re.compile(r"[\s;\.]+$")

# Pre-processing patterns
INLINE_SEPARATOR = re.compile(r"[ \t]+(?:=[ \t]*){2,6}=[ \t]+")
# Question number prefix: at least 3 digits + dot + letter. This conservatively
# matches only block 619's merged 631-659 questions. Lower-numbered questions
# are each in their own ++++ block so don't need internal splitting.
QUESTION_NUMBER_LINE = re.compile(r"^\d{3,4}\.\s*[A-Za-zЀ-ӿĀ-ſÀ-ɏ]")
ABCD_OPTION = re.compile(r"^([A-DА-Г])\.\s*(\*\s*)?(.+)$", re.M)  # noqa: RUF001 - Cyrillic is data

# Telegram Bot API limits (from edge case probes)
MAX_QUESTION = 300
MAX_OPTION = 100
MIN_OPTIONS = 2
MAX_OPTIONS = 10
MAX_EXPLANATION = 200


@dataclass
class ParsedQuestion:
    question: str
    options: list[str]
    correct_index: int
    source_block: str  # 1-based block number, possibly "619.5" for sub-blocks
    warnings: list[str]  # validation warnings (truncated, etc.)

    def to_json(self) -> dict[str, Any]:
        return asdict(self)


def extract_text_from_docx(path: Path) -> str:
    """Return all paragraph text from a .docx, joined by \\n."""
    with zipfile.ZipFile(path) as z, z.open("word/document.xml") as f:
        tree = ET.parse(f)  # noqa: S314 - local .docx supplied by the owner, not untrusted input
    root = tree.getroot()
    texts = []
    for p in root.iter(W_NS + "p"):
        parts = []
        for t in p.iter(W_NS + "t"):
            if t.text:
                parts.append(t.text)
        if parts:
            texts.append("".join(parts))
    return "\n".join(texts)


def _preprocess_inline_separators(block: str) -> str:
    """Convert inline `   = = = =   ` sequences into proper newline-bordered separators."""
    return INLINE_SEPARATOR.sub("\n= = = =\n", block)


def _preprocess_abcd(block: str) -> str:
    """Convert `A. opt`, `B. *opt`, `C. opt`, `D. opt` lines into separator-prefixed
    lines with `#` marking the correct answer."""

    def repl(m: re.Match[str]) -> str:
        marker = "#" if m.group(2) else ""
        return f"= = = =\n{marker}{m.group(3)}"

    return ABCD_OPTION.sub(repl, block)


def _split_multi_question_block(block: str) -> list[str]:
    """If a block contains multiple numbered sub-questions, return them as a list."""
    lines = block.split("\n")
    sub_blocks: list[str] = []
    current: list[str] = []
    for line in lines:
        if QUESTION_NUMBER_LINE.match(line.strip()) and any(c.strip() for c in current):
            sub_blocks.append("\n".join(current))
            current = [line]
        else:
            current.append(line)
    if any(c.strip() for c in current):
        sub_blocks.append("\n".join(current))
    return sub_blocks if sub_blocks else [block]


def _classify_lines(block: str) -> list[tuple[str, str]]:
    """Tag each non-empty line as ('SEP', ''), ('CORRECT', text) or ('TEXT', text)."""
    out: list[tuple[str, str]] = []
    for ln in block.split("\n"):
        s = ln.strip()
        if not s:
            continue
        if SEP_LINE.fullmatch(s):
            out.append(("SEP", ""))
            continue
        if s.lstrip().startswith("#"):
            stripped = HASH_MARK.sub("", s)
            out.append(("CORRECT", stripped))
        else:
            out.append(("TEXT", s))
    return out


def _normalize(text: str) -> str:
    """NFC normalize + collapse whitespace + strip."""
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _strip_question(q: str) -> str:
    q = LEADING_NUMBER.sub("", q)
    return _normalize(q)


def _strip_option(o: str) -> str:
    o = TRAILING_PUNCT.sub("", o)
    return _normalize(o)


def parse_block(block: str, block_no: int | str) -> ParsedQuestion | None:
    items = _classify_lines(block)
    if not items:
        return None

    question_lines: list[str] = []
    options: list[str] = []
    correct_indices: list[int] = []
    seen_boundary = False

    for kind, text in items:
        if not seen_boundary:
            if kind == "TEXT":
                question_lines.append(text)
            elif kind == "SEP":
                seen_boundary = True
            elif kind == "CORRECT":
                # `#` line before any separator — first option (correct)
                seen_boundary = True
                correct_indices.append(0)
                options.append(text)
        else:
            if kind == "TEXT":
                options.append(text)
            elif kind == "CORRECT":
                correct_indices.append(len(options))
                options.append(text)
            # SEP just skipped

    if not question_lines:
        return None

    question = _strip_question(" ".join(question_lines))
    options = [_strip_option(o) for o in options]
    # Remove empty after strip
    paired = [(i, o) for i, o in enumerate(options) if o]
    if not paired:
        return None
    # Re-map correct_indices to new positions
    surviving_indices = {old: new for new, (old, _) in enumerate(paired)}
    options = [o for _, o in paired]
    new_correct = [surviving_indices[i] for i in correct_indices if i in surviving_indices]

    if not new_correct or not question or len(options) < MIN_OPTIONS:
        return None

    warnings: list[str] = []
    if len(new_correct) > 1:
        warnings.append(f"multiple #-marked options ({len(new_correct)}); using first")
    correct_index = new_correct[0]

    if len(question) > MAX_QUESTION:
        warnings.append(f"question truncated from {len(question)} to {MAX_QUESTION}")
        question = question[: MAX_QUESTION - 1] + "…"

    new_options: list[str] = []
    new_correct_index = correct_index
    for i, o in enumerate(options):
        if len(o) > MAX_OPTION:
            warnings.append(f"option[{i}] truncated from {len(o)} to {MAX_OPTION}")
            o = o[: MAX_OPTION - 1] + "…"
        new_options.append(o)
    options = new_options

    if len(options) > MAX_OPTIONS:
        warnings.append(f"truncating from {len(options)} options to {MAX_OPTIONS}")
        if new_correct_index >= MAX_OPTIONS:
            # If correct option got cut off, push it into the kept range:
            # swap with last kept option
            options = [*options[: MAX_OPTIONS - 1], options[new_correct_index]]
            new_correct_index = MAX_OPTIONS - 1
            warnings.append("moved correct option into truncated range (last slot)")
        else:
            options = options[:MAX_OPTIONS]

    if not (0 <= new_correct_index < len(options)):
        return None

    return ParsedQuestion(
        question=question,
        options=options,
        correct_index=new_correct_index,
        source_block=str(block_no),
        warnings=warnings,
    )


def parse_docx(path: Path) -> tuple[list[ParsedQuestion], dict[str, Any]]:
    full = extract_text_from_docx(path)
    raw_blocks = full.split("++++")
    stats: dict[str, Any] = {
        "total_++++ blocks": len(raw_blocks),
        "non_empty_++++ blocks": 0,
        "sub_blocks_after_split": 0,
        "parsed_ok": 0,
        "skipped": 0,
        "with_warnings": 0,
        "skipped_reasons": {},
    }
    questions: list[ParsedQuestion] = []

    for i, raw in enumerate(raw_blocks, 1):
        if not raw.strip():
            continue
        stats["non_empty_++++ blocks"] += 1

        # Pre-process: inline separators, A/B/C/D format
        pre = _preprocess_inline_separators(raw)
        pre = _preprocess_abcd(pre)

        # Split into sub-blocks if multiple numbered questions are present
        sub_blocks = _split_multi_question_block(pre)

        for sub_idx, sb in enumerate(sub_blocks):
            stats["sub_blocks_after_split"] += 1
            block_label = i if len(sub_blocks) == 1 else f"{i}.{sub_idx + 1}"
            parsed = parse_block(sb, block_no=block_label)
            if parsed is None:
                stats["skipped"] += 1
                preview = sb.strip()[:100].replace("\n", " / ")
                stats["skipped_reasons"][block_label] = preview
                continue
            if parsed.warnings:
                stats["with_warnings"] += 1
            questions.append(parsed)
            stats["parsed_ok"] += 1

    return questions, stats


def main(argv: list[str]) -> int:
    src = PROJECT_ROOT / "farmi2026.docx"
    out = DATA_DIR / "parsed_questions.json"
    if len(argv) >= 1 and argv[0]:
        src = Path(argv[0])
    if len(argv) >= 2 and argv[1]:
        out = Path(argv[1])

    questions, stats = parse_docx(src)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps([q.to_json() for q in questions], indent=2, ensure_ascii=False))

    # Stats
    print(f"Source:  {src}")
    print(f"Output:  {out}")
    print(f"Total ++++ blocks:        {stats['total_++++ blocks']}")
    print(f"Non-empty ++++ blocks:    {stats['non_empty_++++ blocks']}")
    print(f"Sub-blocks after split:   {stats['sub_blocks_after_split']}")
    print(f"Parsed OK:                {stats['parsed_ok']}")
    print(f"Skipped:                  {stats['skipped']}")
    print(f"With warnings:            {stats['with_warnings']}")

    if stats["skipped"]:
        print()
        print("Skipped block previews (first 5):")
        for k, v in list(stats["skipped_reasons"].items())[:5]:
            print(f"  block {k}: {v!r}")

    return 0


if __name__ == "__main__":  # pragma: no cover - entry guard; run_cli is tested directly
    sys.exit(run_cli(main, sys.argv[1:]))
