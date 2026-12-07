"""Characterisation of the probe helpers that work on message objects (no Telegram calls)."""

from types import SimpleNamespace
from typing import cast

from pyrogram.types import Message

from quizbot.modules.probe.application.step import _inline_buttons, _slug, _try_decode


def _button(text: str, data: str) -> SimpleNamespace:
    return SimpleNamespace(text=text, callback_data=data)


def test_slug_keeps_ascii_words_and_defaults_to_msg() -> None:
    assert _slug("send_/start") == "send_start"
    assert _slug("!!!") == "msg"


def test_try_decode_reads_base64_json_bytes() -> None:
    import base64
    import json

    raw = base64.urlsafe_b64encode(json.dumps({"a": 1}).encode())
    assert _try_decode(raw) == {"base64_json": {"a": 1}}


def test_try_decode_passes_text_through() -> None:
    assert _try_decode("plain") == "plain"


def test_inline_buttons_reads_the_inline_keyboard() -> None:
    msg = SimpleNamespace(
        reply_markup=SimpleNamespace(
            inline_keyboard=[[_button("Til", "change_lang"), _button("Yordam", "help")]]
        )
    )

    rows = _inline_buttons(cast(Message, msg))

    assert [[b["text"] for b in row] for row in rows] == [["Til", "Yordam"]]
    assert [[b["callback_data_str"] for b in row] for row in rows] == [["change_lang", "help"]]
