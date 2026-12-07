"""Characterisation of the probe-limit flow with a fake Telegram client (0008.17)."""

import asyncio
import json
from collections.abc import Awaitable, Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quizbot.modules.probe.application import probe_limit

MODULE = "quizbot.modules.probe.application.probe_limit"
Handler = Callable[[Any, Any], Awaitable[None]]


class FakeClient:
    """Records the calls and replays what QuizBot would send back."""

    def __init__(self) -> None:
        self.handler: Handler | None = None
        self.polls: list[dict[str, Any]] = []

    def on_message(self, _filter: Any) -> Callable[[Handler], Handler]:
        def register(fn: Handler) -> Handler:
            self.handler = fn
            return fn

        return register

    async def start(self) -> None:
        return None

    async def stop(self) -> None:
        return None

    async def send_poll(self, **kwargs: Any) -> None:
        self.polls.append(kwargs)
        assert self.handler is not None
        await self.handler(None, SimpleNamespace(poll=object(), text=None, id=7))
        await self.handler(None, SimpleNamespace(poll=None, text="ovoz bering", id=8))

    async def vote_poll(self, _chat: int, _msg_id: int, _option: int) -> None:
        assert self.handler is not None
        conf = SimpleNamespace(poll=None, text="testingizda hozirda 1 ta savol bor", id=9)
        await self.handler(None, conf)


@pytest.fixture
def fake_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[FakeClient, Path]:
    client = FakeClient()

    async def no_resolve(_client: Any) -> None:
        return None

    async def no_sleep(_seconds: float) -> None:
        return None

    monkeypatch.setattr(f"{MODULE}.make_client", lambda: client)
    monkeypatch.setattr(f"{MODULE}.resolve_quizbot", no_resolve)
    monkeypatch.setattr(f"{MODULE}.OUTPUT_DIR", tmp_path)
    monkeypatch.setattr("random.uniform", lambda a, b: 0.0)
    monkeypatch.setattr("asyncio.sleep", no_sleep)
    return client, tmp_path


def test_one_successful_probe_is_logged_as_ok(fake_run: tuple[FakeClient, Path]) -> None:
    client, out_dir = fake_run

    asyncio.run(probe_limit.main(max_polls=1, start_offset=0))

    log = json.loads((out_dir / "probe_limit_log.json").read_text(encoding="utf-8"))
    assert [e["kind"] for e in log] == ["OK"]
    assert log[0]["n"] == 1
    assert client.polls[0]["correct_option_id"] == 0
