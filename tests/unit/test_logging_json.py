"""structlog renders JSON and stdlib logging goes through it (0008.22)."""

import io
import json
import logging

from quizbot.infrastructure.observability.logging import configure_logging


def test_stdlib_log_is_one_json_line() -> None:
    stream = io.StringIO()
    configure_logging(stream=stream)

    logging.getLogger("quizbot.test").warning("probe-check")

    record = json.loads(stream.getvalue().strip().splitlines()[-1])
    assert record["event"] == "probe-check"
    assert record["level"] == "warning"
    assert record["logger"] == "quizbot.test"
