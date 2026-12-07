"""Characterisation of the auth CLI without Telegram: state file and usage output."""

import pytest
from src import auth
from src.auth import _load_state, _save_state


@pytest.fixture
def state_path(tmp_path, monkeypatch):
    path = tmp_path / "auth_state.json"
    monkeypatch.setattr(auth, "AUTH_STATE_PATH", path)
    return path


def test_state_round_trip(state_path) -> None:
    _save_state({"needs_2fa": True})

    assert _load_state() == {"needs_2fa": True}


def test_missing_state_loads_as_empty(state_path) -> None:
    assert _load_state() == {}


def test_main_without_arguments_prints_usage_and_fails(capsys) -> None:
    assert auth.main([]) == 1
    assert "Usage:" in capsys.readouterr().out
