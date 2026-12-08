"""Single-step probe: send one command OR click one button on @QuizBot's latest message.

Usage:
    python -m quizbot.modules.probe.application.step send "/start"
    python -m quizbot.modules.probe.application.step click '{"a":"change_lang"}'  # by callback_data
    python -m quizbot.modules.probe.application.step click_text "Til: Oʻzbek"  # by button text

Saves to: output/step_<slug>.json
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import re
import sys
import time
from typing import Any

from pyrogram import filters
from pyrogram.client import Client
from pyrogram.raw import functions
from pyrogram.types import Message

from quizbot.config import OUTPUT_DIR, QUIZBOT_ID
from quizbot.infrastructure.observability.cli import run_cli
from quizbot.infrastructure.observability.context_kurigram import log_context
from quizbot.infrastructure.telegram import make_client, resolve_quizbot

logging.getLogger("pyrogram").setLevel(logging.CRITICAL)
logging.getLogger("asyncio").setLevel(logging.CRITICAL)


def _silence(loop: asyncio.AbstractEventLoop, ctx: dict[str, Any]) -> None:
    msg = str(ctx.get("message", "")) + str(ctx.get("exception", ""))
    if "Peer id invalid" in msg or "get_peer_type" in msg:
        return
    loop.default_exception_handler(ctx)


def _try_decode(data: bytes | str | None) -> Any:
    if data is None:
        return None
    if isinstance(data, str):
        return data
    # raw bytes — try utf-8 JSON, then utf-8 text, finally hex
    try:
        padded = data + b"=" * (-len(data) % 4)
        text = base64.urlsafe_b64decode(padded).decode("utf-8")
        try:
            return {"base64_json": json.loads(text)}
        except json.JSONDecodeError:
            return {"base64_text": text}
    except Exception:  # noqa: S110 - best-effort fallback; the caller handles the raw text
        pass
    try:
        return {"utf8": data.decode("utf-8")}
    except Exception:
        return {"hex": data.hex()}


def _inline_buttons(msg: Message) -> list[list[dict[str, Any]]]:
    rm = getattr(msg, "reply_markup", None)
    kb = getattr(rm, "inline_keyboard", None) if rm else None
    if not kb:
        return []
    out = []
    for row in kb:
        out_row = []
        for btn in row:
            cb = getattr(btn, "callback_data", None)
            out_row.append(
                {
                    "text": btn.text,
                    "callback_data_raw_hex": (cb.hex() if isinstance(cb, bytes) else None),
                    "callback_data_str": (cb if isinstance(cb, str) else None),
                    "callback_data_decoded": _try_decode(cb),
                    "url": getattr(btn, "url", None),
                    "switch_inline_query": getattr(btn, "switch_inline_query", None),
                    "switch_inline_query_current_chat": getattr(
                        btn, "switch_inline_query_current_chat", None
                    ),
                    "login_url": getattr(btn, "login_url", None),
                    "web_app": str(getattr(btn, "web_app", None))
                    if getattr(btn, "web_app", None)
                    else None,
                }
            )
        out.append(out_row)
    return out


def _reply_keyboard(msg: Message) -> list[list[dict[str, Any]]]:
    """Extract reply keyboard buttons.

    Pyrogram v2.0.106 returns `None` for `KeyboardButtonRequestPoll` and possibly
    other newer button types. We record what Pyrogram gives, and a raw-TL pass
    later fills in the gaps.
    """
    rm = getattr(msg, "reply_markup", None)
    kb = getattr(rm, "keyboard", None) if rm else None
    if not kb:
        return []
    out = []
    for row in kb:
        out_row = []
        for btn in row:
            if btn is None:
                out_row.append(
                    {
                        "text": None,
                        "_pyrogram_returned_none": True,
                        "note": (
                            "Pyrogram could not parse this button "
                            "— use _raw_reply_keyboard fallback"
                        ),
                    }
                )
                continue
            out_row.append(
                {
                    "text": getattr(btn, "text", str(btn)),
                    "request_poll": str(getattr(btn, "request_poll", None))
                    if getattr(btn, "request_poll", None)
                    else None,
                    "request_contact": getattr(btn, "request_contact", None),
                    "request_location": getattr(btn, "request_location", None),
                    "web_app": str(getattr(btn, "web_app", None))
                    if getattr(btn, "web_app", None)
                    else None,
                }
            )
        out.append(out_row)
    return out


async def _raw_reply_keyboard(client: Client, msg_id: int) -> list[list[dict[str, Any]]] | None:
    """Fetch the message via raw MTProto and extract the reply keyboard.

    Works around Pyrogram v2 parser bugs for button types like
    KeyboardButtonRequestPoll.
    """
    peer = await client.resolve_peer(QUIZBOT_ID)
    res = await client.invoke(
        functions.messages.GetHistory(  # type: ignore[attr-defined]  # pyrogram.raw stub
            peer=peer,
            offset_id=msg_id + 1,
            offset_date=0,
            add_offset=0,
            limit=1,
            max_id=0,
            min_id=msg_id - 1,
            hash=0,
        )
    )
    if not res.messages:
        return None
    raw_msg = res.messages[0]
    if raw_msg.id != msg_id:
        return None
    rm = getattr(raw_msg, "reply_markup", None)
    rows = getattr(rm, "rows", None) if rm else None
    if not rows:
        return None
    out = []
    for row in rows:
        out_row = []
        for btn in row.buttons:
            entry: dict[str, Any] = {
                "raw_type": type(btn).__name__,
                "text": getattr(btn, "text", None),
            }
            for attr in (
                "quiz",
                "url",
                "data",
                "query",
                "same_peer",
                "fwd_text",
                "request_write_access",
                "phone_number",
                "user_id",
                "peer_type",
            ):
                if hasattr(btn, attr):
                    val = getattr(btn, attr)
                    entry[attr] = val if not isinstance(val, bytes) else val.hex()
            out_row.append(entry)
        out.append(out_row)
    return out


def _reply_markup_info(msg: Message) -> dict[str, Any]:
    rm = getattr(msg, "reply_markup", None)
    if rm is None:
        return {"type": None}
    return {
        "type": type(rm).__name__,
        "resize_keyboard": getattr(rm, "resize_keyboard", None),
        "one_time_keyboard": getattr(rm, "one_time_keyboard", None),
        "selective": getattr(rm, "selective", None),
        "placeholder": getattr(rm, "placeholder", None),
        "is_persistent": getattr(rm, "is_persistent", None),
    }


def _entities(msg: Message) -> list[dict[str, Any]]:
    ents = getattr(msg, "entities", None) or []
    out = []
    for e in ents:
        out.append(
            {
                "type": str(e.type),
                "offset": e.offset,
                "length": e.length,
                "url": getattr(e, "url", None),
                "user": str(getattr(e, "user", None)) if getattr(e, "user", None) else None,
                "language": getattr(e, "language", None),
                "custom_emoji_id": getattr(e, "custom_emoji_id", None),
            }
        )
    return out


def _poll_info(msg: Message) -> dict[str, Any] | None:
    p = getattr(msg, "poll", None)
    if p is None:
        return None
    poll_type = getattr(p, "type", None)
    return {
        "id": getattr(p, "id", None),
        "question": getattr(p, "question", None),
        "options": [
            {"text": opt.text, "voter_count": getattr(opt, "voter_count", None)}
            for opt in (getattr(p, "options", None) or [])
        ],
        "total_voter_count": getattr(p, "total_voter_count", None),
        "is_closed": getattr(p, "is_closed", None),
        "is_anonymous": getattr(p, "is_anonymous", None),
        "type": str(poll_type) if poll_type is not None else None,
        "allows_multiple_answers": getattr(p, "allows_multiple_answers", None),
        "correct_option_id": getattr(p, "correct_option_id", None),
        "explanation": getattr(p, "explanation", None),
        "open_period": getattr(p, "open_period", None),
        "close_date": str(getattr(p, "close_date", None))
        if getattr(p, "close_date", None)
        else None,
    }


def serialize(msg: Message, *, is_edit: bool) -> dict[str, Any]:
    kb = _reply_keyboard(msg)
    has_none = any(b.get("_pyrogram_returned_none") for row in kb for b in row)
    return {
        "msg_id": msg.id,
        "date": msg.date.isoformat() if msg.date else None,
        "is_edit": is_edit,
        "text": msg.text or msg.caption or "",
        "entities": _entities(msg),
        "reply_markup": _reply_markup_info(msg),
        "inline_buttons": _inline_buttons(msg),
        "reply_keyboard": kb,
        "reply_keyboard_needs_raw_fallback": has_none,
        "poll": _poll_info(msg),
        "has_photo": msg.photo is not None,
        "has_video": msg.video is not None,
        "has_animation": msg.animation is not None,
        "has_document": msg.document is not None,
        "via_bot": str(msg.via_bot) if msg.via_bot else None,
        "reply_to_message_id": msg.reply_to_message_id,
    }


async def _enrich_with_raw_fallback(client: Client, replies: list[dict[str, Any]]) -> None:
    """For each reply that has None buttons, fetch raw TL and add the data."""
    for r in replies:
        if r.get("reply_keyboard_needs_raw_fallback"):
            raw_kb = await _raw_reply_keyboard(client, r["msg_id"])
            if raw_kb is not None:
                r["reply_keyboard_raw"] = raw_kb


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_") or "msg"


async def _find_button_in_history(
    client: Client, *, callback_data: str | None, text: str | None, scan_limit: int = 20
) -> tuple[Message, int, int] | None:
    """Scan recent QuizBot messages for one that has the requested button."""
    async for msg in client.get_chat_history(QUIZBOT_ID, limit=scan_limit):
        rm = getattr(msg, "reply_markup", None)
        kb = getattr(rm, "inline_keyboard", None) if rm else None
        if not kb:
            continue
        for r_i, row in enumerate(kb):
            for b_i, btn in enumerate(row):
                cb = btn.callback_data
                cb_str = cb.decode() if isinstance(cb, bytes) else cb
                if callback_data is not None and cb_str == callback_data:
                    return msg, r_i, b_i
                if text is not None and btn.text == text:
                    return msg, r_i, b_i
    return None


async def _do_click(
    client: Client, *, callback_data: str | None, text: str | None
) -> dict[str, Any]:
    """Click a button on @QuizBot — scan recent messages for the matching button."""
    found = await _find_button_in_history(client, callback_data=callback_data, text=text)
    if found is None:
        return {
            "error": "button not found in last 20 messages",
            "looking_for": {"callback_data": callback_data, "text": text},
        }
    msg, r_i, b_i = found
    btn = msg.reply_markup.inline_keyboard[r_i][b_i]  # type: ignore[union-attr]  # reply_markup union
    cb_data = btn.callback_data
    answer = None
    try:
        answer = await client.request_callback_answer(QUIZBOT_ID, msg.id, cb_data)  # type: ignore[arg-type]  # cb_data may be None
    except TimeoutError:
        answer = "TIMEOUT"
    return {
        "clicked": {
            "row": r_i,
            "col": b_i,
            "text": btn.text,
            "callback_data": cb_data.decode() if isinstance(cb_data, bytes) else cb_data,
        },
        "on_msg_id": msg.id,
        "callback_answer": str(answer) if answer is not None else None,
    }


async def run_action(
    action: str, payload: str, *, settle_ms: int = 3500, timeout_s: float = 15.0
) -> dict[str, Any]:
    asyncio.get_event_loop().set_exception_handler(_silence)
    client = make_client()
    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()

    # Register handlers BEFORE start() so pending updates don't leak past.
    @client.on_message(filters.user(QUIZBOT_ID))  # type: ignore[misc]  # pyrogram decorator stub
    @log_context
    async def _on_msg(_: Client, msg: Message) -> None:
        await queue.put(serialize(msg, is_edit=False))

    @client.on_edited_message(filters.user(QUIZBOT_ID))  # type: ignore[misc]  # pyrogram decorator stub
    @log_context
    async def _on_edit(_: Client, msg: Message) -> None:
        await queue.put(serialize(msg, is_edit=True))

    await client.start()
    # Drain any pending updates that arrived during connect.
    await asyncio.sleep(0.7)
    while not queue.empty():
        queue.get_nowait()

    try:
        await resolve_quizbot(client)

        action_info: dict[str, Any] = {"action": action, "payload": payload}

        if action == "send":
            await client.send_message(QUIZBOT_ID, payload)
        elif action == "click":
            action_info["click_result"] = await _do_click(client, callback_data=payload, text=None)
        elif action == "click_text":
            action_info["click_result"] = await _do_click(client, callback_data=None, text=payload)
        elif action == "vote":
            # payload: "<msg_id>:<option_idx>"  e.g. "577553:0"
            mid_s, opt_s = payload.split(":")
            target_msg_id = int(mid_s)
            option_idx = int(opt_s)
            try:
                result = await client.vote_poll(QUIZBOT_ID, target_msg_id, option_idx)
                action_info["vote_result"] = {
                    "msg_id": target_msg_id,
                    "option": option_idx,
                    "ok": True,
                    "result_type": type(result).__name__,
                }
            except Exception as e:
                action_info["vote_result"] = {
                    "msg_id": target_msg_id,
                    "option": option_idx,
                    "ok": False,
                    "error": f"{type(e).__name__}: {e}",
                }
        elif action == "send_poll":
            # payload is JSON: {"q":"...","opts":[...],"correct":N,"expl":"...","anon":bool}
            spec = json.loads(payload)
            kwargs = {
                "chat_id": QUIZBOT_ID,
                "question": spec["q"],
                "options": spec["opts"],
                "is_anonymous": spec.get("anon", False),
                "type": "quiz",
                "correct_option_id": spec["correct"],
            }
            if spec.get("expl"):
                kwargs["explanation"] = spec["expl"]
            action_info["poll_spec"] = {
                "question_len": len(spec["q"]),
                "options_count": len(spec["opts"]),
                "option_lens": [len(o) for o in spec["opts"]],
                "correct": spec["correct"],
                "is_anonymous": kwargs["is_anonymous"],
                "explanation_len": len(spec.get("expl") or ""),
            }
            try:
                sent = await client.send_poll(**kwargs)
                action_info["sent_poll"] = {
                    "msg_id": sent.id,  # type: ignore[union-attr]  # Message | None
                    "question": spec["q"][:120] + ("…" if len(spec["q"]) > 120 else ""),
                    "options_count": len(spec["opts"]),
                    "correct_option_id": spec["correct"],
                }
            except Exception as e:
                action_info["send_error"] = {
                    "type": type(e).__name__,
                    "message": str(e),
                }
        else:
            return {"error": f"unknown action: {action}"}

        replies: list[dict[str, Any]] = []
        try:
            first = await asyncio.wait_for(queue.get(), timeout=timeout_s)
            replies.append(first)
        except TimeoutError:
            pass

        deadline = asyncio.get_event_loop().time() + settle_ms / 1000
        while True:
            remaining = deadline - asyncio.get_event_loop().time()
            if remaining <= 0:
                break
            try:
                more = await asyncio.wait_for(queue.get(), timeout=remaining)
                replies.append(more)
            except TimeoutError:
                break

        await _enrich_with_raw_fallback(client, replies)
        return {
            **action_info,
            "sent_at": time.time(),
            "n_replies": len(replies),
            "replies": replies,
        }
    finally:
        await client.stop()


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Usage:")
        print('  python -m quizbot.modules.probe.application.step send "/start"')
        print('  python -m quizbot.modules.probe.application.step click \'{"a":"change_lang"}\'')
        print('  python -m quizbot.modules.probe.application.step click_text "Til: Oʻzbek"')
        return 1
    action, payload = argv[0], argv[1]
    result = asyncio.run(run_action(action, payload))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    slug = _slug(f"{action}_{payload}")[:80]
    out_path = OUTPUT_DIR / f"step_{slug}.json"
    out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"Saved: {out_path}")
    return 0


if __name__ == "__main__":  # pragma: no cover - entry guard; run_cli is tested directly
    sys.exit(run_cli(main, sys.argv[1:]))
