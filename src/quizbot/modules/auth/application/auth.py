"""3-step interactive auth: send → code → password.

Pyrogram's Client.start() calls input() which blocks shell automation,
so we drive the low-level auth API ourselves and persist phone_code_hash
between invocations.
"""

from __future__ import annotations

import asyncio
import getpass
import json
import os
import sys
from typing import Any

from pyrogram.client import Client
from pyrogram.errors import (
    PhoneCodeExpired,
    PhoneCodeInvalid,
    SessionPasswordNeeded,
)
from rich.console import Console

from quizbot.config import AUTH_STATE_PATH, load_settings
from quizbot.infrastructure.observability.cli import run_cli
from quizbot.infrastructure.telegram import make_client

console = Console()


def _save_state(data: dict[str, Any]) -> None:
    AUTH_STATE_PATH.write_text(json.dumps(data, indent=2))
    os.chmod(AUTH_STATE_PATH, 0o600)


def _load_state() -> dict[str, Any]:
    if not AUTH_STATE_PATH.exists():
        return {}
    data: dict[str, Any] = json.loads(AUTH_STATE_PATH.read_text())
    return data


def _clear_state() -> None:
    if AUTH_STATE_PATH.exists():
        AUTH_STATE_PATH.unlink()


async def cmd_send() -> int:
    settings = load_settings()
    client = make_client(settings, no_updates=True)
    await client.connect()
    try:
        sent = await client.send_code(settings.phone)
        _save_state(
            {
                "phone": settings.phone,
                "phone_code_hash": sent.phone_code_hash,
                "type": sent.type.name if hasattr(sent.type, "name") else str(sent.type),
            }
        )
        console.print(f"[green]✓ Code sent to {settings.phone}[/]")
        console.print(f"  type: {sent.type}")
        console.print(
            "  Next: [bold]python -m quizbot.modules.auth.application.auth code <CODE>[/]"
        )
    finally:
        await client.disconnect()
    return 0


async def cmd_code(code: str) -> int:
    settings = load_settings()
    state = _load_state()
    if not state.get("phone_code_hash"):
        console.print("[red]No phone_code_hash. Run `auth send` first.[/]")
        return 2
    client = make_client(settings, no_updates=True)
    await client.connect()
    try:
        try:
            await client.sign_in(
                phone_number=state["phone"],
                phone_code_hash=state["phone_code_hash"],
                phone_code=code.strip(),
            )
            console.print("[green]✓ Signed in (no 2FA needed).[/]")
            _clear_state()
        except SessionPasswordNeeded:
            console.print(
                "[yellow]2FA required.[/] Run: "
                "[bold]python -m quizbot.modules.auth.application.auth password[/]"
            )
            _save_state({**state, "needs_2fa": True})
            return 3
        except PhoneCodeInvalid:
            console.print("[red]Invalid code.[/]")
            return 4
        except PhoneCodeExpired:
            console.print("[red]Code expired. Run `auth send` again.[/]")
            _clear_state()
            return 5
    finally:
        await client.disconnect()
    return 0


async def cmd_password() -> int:
    settings = load_settings()
    pw = settings.two_fa_password
    if not pw:
        pw = getpass.getpass("2FA password: ")
    client = make_client(settings, no_updates=True)
    await client.connect()
    try:
        await client.check_password(pw)
        console.print("[green]✓ 2FA passed. Session saved.[/]")
        _clear_state()
    finally:
        await client.disconnect()
    return 0


async def cmd_whoami() -> int:
    settings = load_settings()
    client = make_client(settings, no_updates=True)
    await client.connect()
    try:
        me = await client.get_me()
        console.print(f"[green]✓ Logged in as[/] {me.first_name} (@{me.username}) id={me.id}")
    finally:
        await client.disconnect()
    return 0


def cmd_interactive() -> int:
    """Fully interactive login — Pyrogram's built-in flow.

    Phone is pre-filled from .env. The terminal will prompt for:
      - Telegram code (Enter to confirm)
      - 2FA password (if enabled; pre-filled from .env if TG_2FA_PASSWORD is set)
    On success, a .session file is saved in the project root.
    """
    from pyrogram.client import Client as _Client

    settings = load_settings()
    console.print(f"[cyan]Interactive login for {settings.phone}[/]")
    console.print("[dim]Telegram'dan kelgan kodni shu yerga yozing va Enter bosing.[/]")

    client = _Client(
        name=settings.session_name,
        api_id=settings.api_id,
        api_hash=settings.api_hash,
        phone_number=settings.phone,
        password=settings.two_fa_password or None,
        workdir=str(AUTH_STATE_PATH.parent),
        no_updates=True,
    )
    # Pyrogram's start() uses input() for the code which blocks the terminal
    # until the user types it. Perfect for interactive use.
    client.run(_interactive_main(client))  # type: ignore[call-arg, arg-type]  # pyrogram Client.run stub
    return 0


async def _interactive_main(client: Client) -> None:
    await client.start()
    try:
        me = await client.get_me()
        console.print(f"[green]✓ Logged in as[/] {me.first_name} (@{me.username}) id={me.id}")
    finally:
        await client.stop()


def main(argv: list[str]) -> int:
    if not argv:
        console.print(
            "Usage: python -m quizbot.modules.auth.application.auth "
            "{interactive|send|code <CODE>|password|whoami}"
        )
        return 1
    sub = argv[0]
    if sub == "send":
        return asyncio.run(cmd_send())
    if sub == "code":
        if len(argv) < 2:
            console.print("Usage: python -m quizbot.modules.auth.application.auth code <CODE>")
            return 1
        return asyncio.run(cmd_code(argv[1]))
    if sub == "password":
        return asyncio.run(cmd_password())
    if sub == "whoami":
        return asyncio.run(cmd_whoami())
    if sub == "interactive":
        return cmd_interactive()
    console.print(f"Unknown subcommand: {sub}")
    return 1


if __name__ == "__main__":  # pragma: no cover - entry guard; run_cli is tested directly
    sys.exit(run_cli(main, sys.argv[1:]))
