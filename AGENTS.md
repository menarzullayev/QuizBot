# quizbot: rules for people and agents

## Delivery

- `main` changes only through a pull request with green CI. Never push to `main` directly
  (`git config core.hooksPath .githooks` enables the guard; the repository has no server rule).
- Conventional Commits.
- Before a pull request: `uv run ruff format .`, `uv run ruff check .`, `uv run mypy`,
  `uv run pytest`. New or changed lines need 80% test coverage (CI: diff-cover).
- Dependencies are exact pins plus `uv.lock`. Shared libraries follow the central version policy;
  CI rejects a different version.

## Layout

- `src/quizbot/config.py`: paths (repository root, `.env`, `data/`, `output/`) and `Settings`.
- `src/quizbot/infrastructure/`: Telegram client (`telegram.py`) and observability (heartbeat,
  Sentry, the CLI wrapper `run_cli`).
- `src/quizbot/modules/<feature>/application/`: one command-line tool per feature
  (`auth`, `questions` (parser), `quiz` (creator), `probe` (step, probe_limit)).
- `src/quizbot/i18n/locales/{uz,ru,en}/*.ftl`: every key in all three languages, same variables.
- Command-line entry points: `python -m quizbot.modules.<feature>.application.<tool>`.

## Data and behaviour

- `.env`, `data/`, `output/` and the `.session` file are read from the repository root.
- Telegram changes happen only through the tools above. They talk to @QuizBot; nothing else.
- Tests use fake Telegram clients. Characterisation tests freeze the behaviour of each tool
  (`tests/characterization/`); change them only with a reason in the commit message.

## Safety

- Never commit `.env`, session files or plain secrets. sops: `.sops.yaml` uses the shared age
  recipient; encrypt secrets under `secrets/`.
- Never log or report tokens, keys, phone numbers or private messages. Heartbeat and Sentry get no
  user or chat ids.
