# Notes bot

A Discord bot that stores one Google Drive link per subject code. Commands are in `bot.py`, storage in `database.py`.

There are no tests. Format with `black -l 100 .`

## Writing

- README and docs: no emojis in headings, no "Key Features" marketing, no "it's not just X, it's Y".
- Use the standard technical term in code, comments, docs and commits: mock, timeout, emulator, fixture.
- Comments say why, never what the code does.
- Commits: short, lowercase, imperative. `fix token refresh bug`, not `feat(auth): enhance JWT lifecycle resilience`.
- When rewriting the README, ask for a few paragraphs the owner wrote and match that voice.

## Accuracy

- Say what was tested and how. Don't claim a check that didn't happen.
- Never commit `.env`, a bot token or a database file.
