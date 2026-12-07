"""Command-line entry points through run_cli (no network, no writes to data/ or output/)."""

from typing import Any

import pytest

from quizbot.infrastructure.observability import cli
from quizbot.modules.auth.application import auth
from quizbot.modules.probe.application import probe_limit, step
from quizbot.modules.quiz.application import creator


@pytest.fixture(autouse=True)
def _no_env_file(monkeypatch: pytest.MonkeyPatch) -> None:
    # Never read the owner's .env from a test; monitoring stays off.
    monkeypatch.setattr(cli, "load_dotenv", lambda *a, **k: None)
    monkeypatch.delenv("HC_PING_KEY", raising=False)
    monkeypatch.delenv("SENTRY_DSN", raising=False)


@pytest.mark.parametrize("main", [auth.main, step.main, creator.main])
def test_no_argument_run_prints_usage_and_exits_1(main: Any) -> None:
    assert cli.run_cli(main, []) == 1


def test_probe_cli_passes_polls_and_offset(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}

    async def fake_main(max_polls: int = 60, start_offset: int = 0) -> None:
        seen.update(max_polls=max_polls, start_offset=start_offset)

    monkeypatch.setattr(probe_limit, "main", fake_main)

    assert probe_limit._cli(["5", "2"]) == 0
    assert seen == {"max_polls": 5, "start_offset": 2}


def test_probe_cli_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}

    async def fake_main(max_polls: int = 60, start_offset: int = 0) -> None:
        seen.update(max_polls=max_polls, start_offset=start_offset)

    monkeypatch.setattr(probe_limit, "main", fake_main)

    assert probe_limit._cli([]) == 0
    assert seen == {"max_polls": 60, "start_offset": 0}
