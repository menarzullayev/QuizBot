"""Shared client setup and constants."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from pyrogram.client import Client

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = PROJECT_ROOT / ".env"
AUTH_STATE_PATH = PROJECT_ROOT / ".auth_state.json"
OUTPUT_DIR = PROJECT_ROOT / "output"
DATA_DIR = PROJECT_ROOT / "data"

QUIZBOT_USERNAME = "QuizBot"
QUIZBOT_ID = 983000232


@dataclass(frozen=True)
class Settings:
    api_id: int
    api_hash: str
    phone: str
    session_name: str
    two_fa_password: str | None


def load_settings() -> Settings:
    load_dotenv(ENV_PATH)
    api_id = os.environ.get("API_ID")
    api_hash = os.environ.get("API_HASH")
    phone = os.environ.get("PHONE")
    session_name = os.environ.get("SESSION_NAME", "quizmaker")
    pw = os.environ.get("TG_2FA_PASSWORD") or None
    if not (api_id and api_hash and phone):
        raise RuntimeError(
            f"Missing required env vars (API_ID, API_HASH, PHONE) in {ENV_PATH}"
        )
    return Settings(
        api_id=int(api_id),
        api_hash=api_hash,
        phone=phone,
        session_name=session_name,
        two_fa_password=pw,
    )


def make_client(settings: Settings | None = None, *, no_updates: bool = False) -> Client:
    s = settings or load_settings()
    return Client(
        name=s.session_name,
        api_id=s.api_id,
        api_hash=s.api_hash,
        workdir=str(PROJECT_ROOT),
        no_updates=no_updates,
    )


async def resolve_quizbot(client: Client) -> None:
    """Pre-cache QuizBot peer to avoid PEER_ID_INVALID on first send."""
    await client.get_users(QUIZBOT_USERNAME)
