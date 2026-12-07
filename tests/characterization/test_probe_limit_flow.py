"""Characterisation of the probe-limit flow with a fake Telegram client (0008.17)."""

import asyncio
import json
from types import SimpleNamespace

import pytest
from src import probe_limit


class FakeClient:
    """Records the calls and replays what QuizBot would send back."""

    def __init__(self) -> None:
        self.handler = None
        self.polls: list[dict] = []

    def on_message(self, _filter):
        def register(fn):
            self.handler = fn
            return fn

        return register

    async def start(self) -> None:
        return None

    async def stop(self) -> None:
        return None

    async def send_poll(self, **kwargs) -> None:
        self.polls.append(kwargs)
        await self.handler(None, SimpleNamespace(poll=object(), text=None, id=7))
        await self.handler(None, SimpleNamespace(poll=None, text="ovoz bering", id=8))

    async def vote_poll(self, _chat, _msg_id, _option) -> None:
        await self.handler(
            None, SimpleNamespace(poll=None, text="testingizda hozirda 1 ta savol bor", id=9)
        )


@pytest.fixture
def fake_run(tmp_path, monkeypatch):
    client = FakeClient()

    async def no_resolve(_client) -> None:
        return None

    monkeypatch.setattr(probe_limit, "make_client", lambda: client)
    monkeypatch.setattr(probe_limit, "resolve_quizbot", no_resolve)
    monkeypatch.setattr(probe_limit, "OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(probe_limit.random, "uniform", lambda a, b: 0.0)

    async def no_sleep(_s: float) -> None:
        return None

    monkeypatch.setattr(probe_limit.asyncio, "sleep", no_sleep)
    return client, tmp_path


def test_one_successful_probe_is_logged_as_ok(fake_run) -> None:
    client, out_dir = fake_run

    asyncio.run(probe_limit.main(max_polls=1, start_offset=0))

    log = json.loads((out_dir / "probe_limit_log.json").read_text(encoding="utf-8"))
    assert [e["kind"] for e in log] == ["OK"]
    assert log[0]["n"] == 1
    assert client.polls[0]["correct_option_id"] == 0
