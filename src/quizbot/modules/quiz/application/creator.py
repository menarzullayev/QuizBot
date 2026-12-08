"""Production quiz creator — automates @QuizBot to publish parsed_questions.json.

CLI:
    python -m quizbot.modules.quiz.application.creator status  # show resume state
    python -m quizbot.modules.quiz.application.creator dry-run --size 5  # print plan
    python -m quizbot.modules.quiz.application.creator run --start 0 --size 50  # from batch 0
    python -m quizbot.modules.quiz.application.creator run --resume  # continue where we left off
    python -m quizbot.modules.quiz.application.creator reset  # wipe resume state

Default settings:
    batch_size = 50
    time_label = "30 soniya"
    shuffle_label = "Barchasini aralashtirish"
    title_prefix = "Farmi2026"

Resume state is in output/creator_state.json.
"""

from __future__ import annotations

import asyncio
import json
import logging
import random
import re
import sys
import time
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any

from pyrogram import filters
from pyrogram.client import Client
from pyrogram.errors import FloodWait
from pyrogram.types import Message

from quizbot.config import DATA_DIR, OUTPUT_DIR, QUIZBOT_ID
from quizbot.infrastructure.observability.cli import run_cli
from quizbot.infrastructure.observability.context_kurigram import log_context
from quizbot.infrastructure.telegram import make_client, resolve_quizbot

logging.getLogger("pyrogram").setLevel(logging.CRITICAL)
logging.getLogger("asyncio").setLevel(logging.CRITICAL)


# ---------------------------------------------------------------------------
# Constants

DEFAULT_BATCH_SIZE = 50
DEFAULT_TIME_LABEL = "30 soniya"
DEFAULT_SHUFFLE_LABEL = "Barchasini aralashtirish"
DEFAULT_TITLE_PREFIX = "Farmi2026"

PARSED_PATH = DATA_DIR / "parsed_questions.json"
STATE_PATH = OUTPUT_DIR / "creator_state.json"
LOG_PATH = OUTPUT_DIR / "creator.log"

# Validation limits (mirrors parser.py)
MAX_QUESTION = 300
MAX_OPTION = 100
MAX_OPTIONS = 10


# ---------------------------------------------------------------------------
# State


@dataclass
class BatchRecord:
    index: int
    share_token: str | None
    question_start: int  # inclusive index into all_questions
    question_end: int  # exclusive
    completed_at: str | None
    title: str


@dataclass
class CreatorState:
    batch_size: int = DEFAULT_BATCH_SIZE
    title_prefix: str = DEFAULT_TITLE_PREFIX
    time_label: str = DEFAULT_TIME_LABEL
    shuffle_label: str = DEFAULT_SHUFFLE_LABEL
    total_questions: int = 0
    completed_batches: list[BatchRecord] = field(default_factory=list)
    next_batch_index: int = 0
    started_at: str | None = None
    last_action_at: str | None = None

    @classmethod
    def load(cls) -> CreatorState:
        if not STATE_PATH.exists():
            return cls()
        d = json.loads(STATE_PATH.read_text())
        d["completed_batches"] = [BatchRecord(**b) for b in d.get("completed_batches", [])]
        return cls(**d)

    def save(self) -> None:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        STATE_PATH.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False))


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


# ---------------------------------------------------------------------------
# Logging


def _log(msg: str) -> None:
    line = f"[{_now_iso()}] {msg}"
    print(line)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a") as f:
        f.write(line + "\n")


# ---------------------------------------------------------------------------
# Client wrapper with reply collection


class BotSession:
    """Async wrapper that owns a Pyrogram client and a reply queue."""

    def __init__(self, settle_ms: int = 2200, reply_timeout: float = 30.0):
        self.client = make_client()
        self.queue: asyncio.Queue[Message] = asyncio.Queue()
        self.settle_ms = settle_ms
        self.reply_timeout = reply_timeout
        self._register_handlers()

    def _register_handlers(self) -> None:
        @self.client.on_message(filters.user(QUIZBOT_ID))  # type: ignore[misc]  # pyrogram decorator stub
        @log_context
        async def _on_msg(_: Client, msg: Message) -> None:
            await self.queue.put(msg)

        @self.client.on_edited_message(filters.user(QUIZBOT_ID))  # type: ignore[misc]  # pyrogram decorator stub
        @log_context
        async def _on_edit(_: Client, msg: Message) -> None:
            await self.queue.put(msg)

    async def start(self) -> None:
        await self.client.start()
        await asyncio.sleep(0.7)
        while not self.queue.empty():
            self.queue.get_nowait()
        await resolve_quizbot(self.client)

    async def stop(self) -> None:
        await self.client.stop()

    async def _drain(self) -> None:
        while not self.queue.empty():
            self.queue.get_nowait()

    async def _await_replies(self, *, expected: int = 1) -> list[Message]:
        replies: list[Message] = []
        try:
            first = await asyncio.wait_for(self.queue.get(), timeout=self.reply_timeout)
            replies.append(first)
        except TimeoutError:
            return replies
        deadline = asyncio.get_event_loop().time() + self.settle_ms / 1000
        while True:
            remaining = deadline - asyncio.get_event_loop().time()
            if remaining <= 0 and len(replies) >= expected:
                break
            try:
                more = await asyncio.wait_for(self.queue.get(), timeout=max(remaining, 0.1))
                replies.append(more)
            except TimeoutError:
                break
        return replies

    async def _rate_limit(self) -> None:
        await asyncio.sleep(random.uniform(1.2, 1.8))  # noqa: S311 - pacing jitter, not security

    async def _retrying(self, coro_factory: Callable[[], Awaitable[Any]]) -> Any:
        """Run a coroutine factory with FloodWait retry."""
        for attempt in range(5):
            try:
                return await coro_factory()
            except FloodWait as e:
                _log(f"FloodWait {e.value}s (attempt {attempt + 1}/5)")
                await asyncio.sleep(e.value + 2)  # type: ignore[operator]  # FloodWait.value is typed Optional
        raise RuntimeError("FloodWait retries exhausted")

    async def send_text(self, text: str) -> list[Message]:
        await self._rate_limit()
        await self._drain()
        await self._retrying(lambda: self.client.send_message(QUIZBOT_ID, text))
        return await self._await_replies()

    async def send_quiz_poll(
        self,
        question: str,
        options: list[str],
        correct: int,
        explanation: str | None = None,
    ) -> list[Message]:
        await self._rate_limit()
        await self._drain()
        kwargs: dict[str, Any] = {
            "chat_id": QUIZBOT_ID,
            "question": question,
            "options": options,
            "is_anonymous": False,
            "type": "quiz",
            "correct_option_id": correct,
        }
        if explanation:
            kwargs["explanation"] = explanation
        await self._retrying(lambda: self.client.send_poll(**kwargs))
        return await self._await_replies(expected=2)

    async def vote_poll(self, poll_msg_id: int, option_idx: int) -> list[Message]:
        await self._rate_limit()
        await self._drain()
        await self._retrying(lambda: self.client.vote_poll(QUIZBOT_ID, poll_msg_id, option_idx))
        return await self._await_replies()


# ---------------------------------------------------------------------------
# Quiz creation flow


@dataclass
class QuestionItem:
    question: str
    options: list[str]
    correct_index: int
    source_block: str


def load_questions() -> list[QuestionItem]:
    if not PARSED_PATH.exists():
        raise FileNotFoundError(
            f"{PARSED_PATH} missing. Run `python -m quizbot.modules.questions.application.parser` "
            "first."
        )
    raw = json.loads(PARSED_PATH.read_text())
    return [
        QuestionItem(
            question=q["question"],
            options=q["options"],
            correct_index=q["correct_index"],
            source_block=str(q["source_block"]),
        )
        for q in raw
    ]


def _validate_question(q: QuestionItem) -> tuple[bool, str | None]:
    if not q.question or len(q.question) > MAX_QUESTION:
        return False, f"question length {len(q.question)} out of [1, {MAX_QUESTION}]"
    if not (2 <= len(q.options) <= MAX_OPTIONS):
        return False, f"options count {len(q.options)} out of [2, {MAX_OPTIONS}]"
    for i, opt in enumerate(q.options):
        if not opt or len(opt) > MAX_OPTION:
            return False, f"option[{i}] length {len(opt)} out of [1, {MAX_OPTION}]"
    if not (0 <= q.correct_index < len(q.options)):
        return False, f"correct_index {q.correct_index} out of range"
    return True, None


TOKEN_REGEX = re.compile(r"t\.me/QuizBot\?start=(\S+)")
COUNT_REGEX = re.compile(r"hozirda\s+(\d+)\s+ta\s+savol")


async def create_one_batch(
    sess: BotSession,
    title: str,
    questions: list[QuestionItem],
    *,
    time_label: str,
    shuffle_label: str,
) -> str:
    """Walk through @QuizBot's flow to publish ONE batch. Returns share token."""
    _log(f"Batch start: title={title!r}, {len(questions)} questions")

    # Step 0: clean slate
    await sess.send_text("/cancel")

    # Step 1: /newquiz
    replies = await sess.send_text("/newquiz")
    _ensure_text(replies, "sarlavhasini", step="newquiz")

    # Step 2: title
    replies = await sess.send_text(title)
    _ensure_text(replies, "tavsifini", step="title")

    # Step 3: /skip
    replies = await sess.send_text("/skip")
    _ensure_text(replies, "soʻrovnoma", step="skip")

    # Step 4: questions
    for i, q in enumerate(questions, 1):
        ok, reason = _validate_question(q)
        if not ok:
            _log(f"  SKIP q{i} [block {q.source_block}]: {reason}")
            continue

        replies = await sess.send_quiz_poll(
            question=q.question, options=q.options, correct=q.correct_index
        )
        bot_poll_msg = next((m for m in replies if m.poll is not None), None)
        if bot_poll_msg is None:
            raise RuntimeError(
                f"q{i} [block {q.source_block}]: no bot poll in {len(replies)} replies"
            )

        replies = await sess.vote_poll(bot_poll_msg.id, q.correct_index)
        conf = next((m for m in replies if m.text and "ta savol bor" in m.text), None)
        if conf is None:
            # Fallback: wait a bit, then check chat history directly.
            await asyncio.sleep(3)
            async for m in sess.client.get_chat_history(QUIZBOT_ID, limit=3):
                if m.text and "ta savol bor" in m.text:
                    conf = m
                    break
        if conf is None:
            raise RuntimeError(
                f"q{i} [block {q.source_block}]: no count confirmation "
                f"in {len(replies)} replies (and not in last 3 history msgs)"
            )
        m_count = COUNT_REGEX.search(conf.text)  # type: ignore[arg-type]  # Message.text is Optional
        actual = int(m_count.group(1)) if m_count else None
        if actual is None:
            raise RuntimeError(f"q{i}: cannot parse count from {conf.text!r}")
        if actual % 10 == 0 or actual == len(questions):
            _log(f"  q{i:>3} [block {q.source_block}]: bot says {actual} ta savol")

    # Step 5: /done
    replies = await sess.send_text("/done")
    _ensure_text(replies, "vaqt belgilang", step="done")

    # Step 6: time
    replies = await sess.send_text(time_label)
    _ensure_text(replies, "aralashtirilsinmi", step="time")

    # Step 7: shuffle
    replies = await sess.send_text(shuffle_label)
    # Bot sends "👍 Test tuzildi" + quiz card with t.me/QuizBot?start=<token>
    card = next((m for m in replies if m.text and "t.me/QuizBot?start=" in m.text), None)
    if card is None:
        raise RuntimeError(f"No quiz card after shuffle. Replies: {[m.text[:80] for m in replies]}")  # type: ignore[index]  # Message.text is Optional
    m_token = TOKEN_REGEX.search(card.text)  # type: ignore[arg-type]  # Message.text is Optional
    if m_token is None:
        raise RuntimeError(f"Cannot extract token from card: {card.text!r}")
    token = m_token.group(1)
    _log(f"Batch done: token={token}")
    return token


def _ensure_text(replies: list[Message], substring: str, *, step: str) -> None:
    matched = any(m.text and substring in m.text for m in replies)
    if not matched:
        previews = [(m.text or "")[:80] for m in replies]
        raise RuntimeError(f"step {step}: expected {substring!r}; got {previews}")


# ---------------------------------------------------------------------------
# Orchestrator


async def run(
    *,
    batch_size: int,
    start_batch: int | None,
    resume: bool,
    dry_run: bool,
    title_prefix: str | None = None,
    max_batches: int | None = None,
    time_label: str | None = None,
    shuffle_label: str | None = None,
) -> int:
    state = CreatorState.load() if resume else CreatorState()
    questions = load_questions()
    state.total_questions = len(questions)
    state.batch_size = batch_size
    if title_prefix:
        state.title_prefix = title_prefix
    if time_label:
        state.time_label = time_label
    if shuffle_label:
        state.shuffle_label = shuffle_label
    if state.started_at is None:
        state.started_at = _now_iso()

    total_batches = (len(questions) + batch_size - 1) // batch_size
    _log(
        f"Loaded {len(questions)} questions, batch_size={batch_size}, total_batches={total_batches}"
    )

    if resume:
        first = state.next_batch_index
    elif start_batch is not None:
        first = start_batch
    else:
        first = 0

    if first >= total_batches:
        _log(f"Nothing to do: first={first}, total={total_batches}")
        return 0

    last_batch_exclusive = (
        min(total_batches, first + max_batches) if max_batches is not None else total_batches
    )

    if dry_run:
        for b in range(first, last_batch_exclusive):
            qs = questions[b * batch_size : (b + 1) * batch_size]
            title = f"{state.title_prefix} — part {b + 1}/{total_batches}"
            print(f"\n=== BATCH {b}: {title}  ({len(qs)} questions) ===")
            for i, q in enumerate(qs[:3], 1):
                print(
                    f"  q{i}: {q.question[:60]}  ({len(q.options)} opts, correct={q.correct_index})"
                )
            if len(qs) > 3:
                print(f"  ... + {len(qs) - 3} more")
        return 0

    sess = BotSession()
    await sess.start()
    try:
        for b in range(first, last_batch_exclusive):
            qs_slice = questions[b * batch_size : (b + 1) * batch_size]
            title = f"{state.title_prefix} — part {b + 1}/{total_batches}"
            t0 = time.time()
            try:
                token = await create_one_batch(
                    sess,
                    title=title,
                    questions=qs_slice,
                    time_label=state.time_label,
                    shuffle_label=state.shuffle_label,
                )
            except Exception as e:
                _log(f"BATCH {b} FAILED: {type(e).__name__}: {e}")
                state.save()
                raise
            state.completed_batches.append(
                BatchRecord(
                    index=b,
                    share_token=token,
                    question_start=b * batch_size,
                    question_end=b * batch_size + len(qs_slice),
                    completed_at=_now_iso(),
                    title=title,
                )
            )
            state.next_batch_index = b + 1
            state.last_action_at = _now_iso()
            state.save()
            elapsed = time.time() - t0
            _log(f"Batch {b}: token={token} in {elapsed:.0f}s")
            # 30s cooldown between batches to avoid flood
            if b + 1 < total_batches:
                await asyncio.sleep(20)
    finally:
        await sess.stop()
    return 0


def cmd_status() -> int:
    state = CreatorState.load()
    print(f"Title prefix:        {state.title_prefix}")
    print(f"Batch size:          {state.batch_size}")
    print(f"Total questions:     {state.total_questions}")
    print(f"Completed batches:   {len(state.completed_batches)}")
    print(f"Next batch index:    {state.next_batch_index}")
    print(f"Started at:          {state.started_at}")
    print(f"Last action at:      {state.last_action_at}")
    if state.completed_batches:
        print("\nCompleted batches:")
        for b in state.completed_batches:
            print(
                f"  [{b.index:>3}] q{b.question_start}-{b.question_end - 1}  "
                f"token={b.share_token}  title={b.title}"
            )
    return 0


def cmd_reset() -> int:
    if STATE_PATH.exists():
        STATE_PATH.unlink()
        print(f"Removed {STATE_PATH}")
    return 0


# ---------------------------------------------------------------------------
# CLI


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 1
    cmd = argv[0]
    args = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
    flags = {a for a in argv[1:] if "=" not in a}

    if cmd == "status":
        return cmd_status()
    if cmd == "reset":
        return cmd_reset()

    batch_size = int(args.get("--size", DEFAULT_BATCH_SIZE))
    start_batch = int(args["--start"]) if "--start" in args else None
    max_batches = int(args["--max-batches"]) if "--max-batches" in args else None
    title_prefix = args.get("--prefix")
    time_label = args.get("--time")
    shuffle_label = args.get("--shuffle")
    resume = "--resume" in flags

    if cmd == "dry-run":
        return asyncio.run(
            run(
                batch_size=batch_size,
                start_batch=start_batch,
                resume=resume,
                dry_run=True,
                title_prefix=title_prefix,
                max_batches=max_batches,
                time_label=time_label,
                shuffle_label=shuffle_label,
            )
        )
    if cmd == "run":
        return asyncio.run(
            run(
                batch_size=batch_size,
                start_batch=start_batch,
                resume=resume,
                dry_run=False,
                title_prefix=title_prefix,
                max_batches=max_batches,
                time_label=time_label,
                shuffle_label=shuffle_label,
            )
        )
    print(f"Unknown command: {cmd}")
    return 1


if __name__ == "__main__":  # pragma: no cover - entry guard; run_cli is tested directly
    sys.exit(run_cli(main, sys.argv[1:]))
