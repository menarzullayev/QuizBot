# quizbot

Command-line tools that build quizzes in @QuizBot from question files (`farmi2026.docx`).
Python 3.14, Kurigram (MTProto), uv.

## Setup

```powershell
uv sync --frozen --all-groups
Copy-Item .env.example .env   # then fill API_ID, API_HASH, PHONE
```

Credentials come from <https://my.telegram.org/apps>. Keep `.env` and the session file out of git.

## Tools

| Command | Purpose |
|---|---|
| `python -m quizbot.modules.auth.application.auth interactive` | log in and create the session |
| `python -m quizbot.modules.questions.application.parser [file.docx]` | parse questions into `data/parsed_questions.json` |
| `python -m quizbot.modules.quiz.application.creator status` | show the resume state |
| `python -m quizbot.modules.quiz.application.creator dry-run --size 5` | print the plan |
| `python -m quizbot.modules.quiz.application.creator run --start 0 --size 50` | publish quizzes |
| `python -m quizbot.modules.probe.application.step send "/start"` | send one command, save the bot's reply |
| `python -m quizbot.modules.probe.application.probe_limit [max] [offset]` | find the question limit |

Output goes to `output/`. The creator resumes from its state file.

## Monitoring (optional)

- `HC_PING_KEY`: Healthchecks.io ping key. Each run pings `quizbot-bot` (`/start`, then ok or `/fail`).
- `SENTRY_DSN`: errors only, without tokens or user ids.
- `QUIZBOT_LANG`: language of the monitoring status line (uz, ru, en).

Both stay off when unset.

## Tests and checks

```powershell
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run pytest -q
```

## Licence

Proprietary. See `LICENSE`. Security issues: see `SECURITY.md`.
