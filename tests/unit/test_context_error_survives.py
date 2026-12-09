"""The Kurigram log context must survive an error: the framework logs it after the wrapper returned.

Decision 0008.76, the same rule as docs/standards/logging.
"""

import structlog

from quizbot.observability.context_kurigram import log_context


async def test_kurigram_error_keeps_the_handler_context() -> None:
    structlog.contextvars.clear_contextvars()

    @log_context
    async def fails(client: object, update: object) -> None:
        raise ValueError("boom")

    try:
        await fails(None, None)
    except ValueError:
        pass
    assert "fails" in structlog.contextvars.get_contextvars()["handler"]
    structlog.contextvars.clear_contextvars()
