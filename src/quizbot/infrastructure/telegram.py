"""Telegram client construction (pyrogram/kurigram)."""

from __future__ import annotations

from pyrogram.client import Client

from quizbot.config import PROJECT_ROOT, QUIZBOT_USERNAME, Settings, load_settings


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
