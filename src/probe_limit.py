"""Probe: send polls in a loop until the bot rejects or shows a limit message."""

from __future__ import annotations

import asyncio
import json
import logging
import random
import re
import sys

from pyrogram import filters
from pyrogram.errors import FloodWait
from pyrogram.types import Message
from src.common import OUTPUT_DIR, QUIZBOT_ID, make_client, resolve_quizbot

logging.getLogger("pyrogram").setLevel(logging.CRITICAL)
logging.getLogger("asyncio").setLevel(logging.CRITICAL)


async def main(max_polls: int = 60, start_offset: int = 0):
    asyncio.get_event_loop().set_exception_handler(lambda _loop, _ctx: None)
    client = make_client()
    queue: asyncio.Queue[Message] = asyncio.Queue()

    @client.on_message(filters.user(QUIZBOT_ID))
    async def on_msg(_, msg: Message):
        await queue.put(msg)

    await client.start()
    await asyncio.sleep(0.7)
    while not queue.empty():
        queue.get_nowait()

    await resolve_quizbot(client)

    log = []

    def record(n, kind, content):
        entry = {"n": n, "kind": kind, "content": content}
        log.append(entry)
        print(f"[{n:>3}] {kind:>10}: {content[:100]}")

    try:
        for i in range(1, max_polls + 1):
            n = start_offset + i  # logical question number for bot
            q_text = f"Limit probe Q{n} — what is {n}+{n}?"
            opts = [str(n + n), str(n + n + 1), str(n + n - 1), str(n + n + 2)]
            try:
                await client.send_poll(
                    chat_id=QUIZBOT_ID,
                    question=q_text,
                    options=opts,
                    is_anonymous=False,
                    type="quiz",
                    correct_option_id=0,
                )
            except FloodWait as e:
                record(n, "FLOOD", f"wait {e.value}s")
                await asyncio.sleep(e.value + 1)
                continue
            except Exception as e:
                record(n, "SEND_ERR", f"{type(e).__name__}: {e}")
                break

            # collect bot replies (poll repost + vote prompt)
            bot_poll_msg = None
            try:
                for _ in range(2):
                    m = await asyncio.wait_for(queue.get(), timeout=10)
                    if m.poll is not None:
                        bot_poll_msg = m
                    elif "ovoz bering" not in (m.text or ""):
                        record(n, "UNEXPECTED", m.text or "(empty)")
            except TimeoutError:
                pass

            if bot_poll_msg is None:
                record(n, "NO_POLL", "bot didn't repost poll — possible limit")
                # try draining queue for limit message
                try:
                    m = await asyncio.wait_for(queue.get(), timeout=3)
                    record(n, "LIMIT_MSG?", m.text or "(empty)")
                except TimeoutError:
                    pass
                break

            # vote
            try:
                await client.vote_poll(QUIZBOT_ID, bot_poll_msg.id, 0)
            except Exception as e:
                record(n, "VOTE_ERR", f"{type(e).__name__}: {e}")
                break

            # confirmation
            try:
                conf = await asyncio.wait_for(queue.get(), timeout=10)
                conf_text = conf.text or ""
                # Validate that the question count matches expectations.
                # Bot says: "...testingizda hozirda N ta savol bor..."
                m_count = re.search(r"hozirda\s+(\d+)\s+ta\s+savol", conf_text)
                actual = int(m_count.group(1)) if m_count else None
                status = "OK" if actual == n else f"COUNT_MISMATCH(got={actual},want={n})"
                record(n, status, conf_text[:90])
                if actual is None:
                    record(n, "NO_COUNT", "no 'N ta savol' phrase — likely limit reached")
                    break
                if actual != n:
                    # Likely hit the limit — bot didn't add this question
                    break
            except TimeoutError:
                record(n, "NO_CONF", "no confirmation reply received")
                break

            await asyncio.sleep(random.uniform(1.2, 2.0))  # noqa: S311 - polling jitter, not security
    finally:
        out = OUTPUT_DIR / "probe_limit_log.json"
        out.write_text(json.dumps(log, indent=2, ensure_ascii=False))
        print(f"\nSaved: {out}  ({len(log)} entries)")
        await client.stop()


if __name__ == "__main__":
    max_n = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    offset = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    asyncio.run(main(max_polls=max_n, start_offset=offset))
