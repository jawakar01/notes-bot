# Discord notes bot

A Discord bot that keeps Google Drive links to study notes, one per subject code. Students type `!notes DE` and get the link. Server administrators add and remove links from chat.

It is written in Python with [discord.py](https://github.com/Rapptz/discord.py) and stores the links in PostgreSQL or SQLite.

## Commands

| Command | Who | What it does |
| :--- | :--- | :--- |
| `!notes <subject_code>` | Everyone | Posts the link for a subject. `de`, `De` and `DE` all work |
| `!listnotes` | Everyone | Lists every subject, split over several messages when the list is long |
| `!addsubject <subject_code> <link>` | Administrators | Adds a subject, or replaces its link |
| `!removesubject <subject_code>` | Administrators | Deletes a subject |
| `!help` | Everyone | Shows the commands |

Set `COMMAND_PREFIX` to use something other than `!`.

## Create the bot in Discord

1. In the [Discord Developer Portal](https://discord.com/developers/applications), click **New Application** and name it.
2. Under **Bot**, click **Reset Token** and copy the token.
3. On the same page, turn on **Message Content Intent**. Without it the bot can't read commands.
4. Under **OAuth2 > URL Generator**, tick the `bot` scope and these permissions: View Channels, Send Messages, Embed Links, Read Message History.
5. Open the generated URL to invite the bot to your server.

## Run it on your computer

You need Python 3.10 or newer.

```bash
git clone https://github.com/jawakar01/notes-bot.git
cd notes-bot
python -m venv venv

# Windows (PowerShell)
.\venv\Scripts\Activate.ps1
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Put your token in `.env` as `DISCORD_TOKEN`, then start the bot:

```bash
python bot.py
```

It logs `Ready to receive commands!` once it has connected.

## Settings

These go in `.env`, or in your host's environment variables.

| Variable | Default | Meaning |
| :--- | :--- | :--- |
| `DISCORD_TOKEN` | none, required | The bot token |
| `COMMAND_PREFIX` | `!` | What commands start with |
| `DATABASE_URL` | empty | A PostgreSQL URL. When it is empty, the bot uses SQLite |
| `SQLITE_PATH` | `notes.db` | Where the SQLite file goes |

## Deploy to Railway

Create a [Railway](https://railway.app) project from the GitHub repo and set `DISCORD_TOKEN` on the bot's service. The `Procfile` starts it with `python bot.py`. Then choose where the links are kept, because a SQLite file on Railway's normal disk is lost on every deploy:

- **PostgreSQL:** add a PostgreSQL database to the project, then add a reference to its `DATABASE_URL` in the bot's variables.
- **SQLite on a volume:** add a volume mounted at `/data` and set `SQLITE_PATH` to `/data/notes.db`.

## Troubleshooting

| Problem | Fix |
| :--- | :--- |
| `PrivilegedIntentsRequired` at startup | Turn on **Message Content Intent** in the Developer Portal |
| `Discord Bot Token not found!` | Set `DISCORD_TOKEN` in `.env` or in Railway |
| The bot is online but doesn't answer | Check the prefix, and that it has Send Messages and Embed Links in that channel |
| Links disappear after a deploy on Railway | Use PostgreSQL or a volume, as above |

`.gitignore` leaves out `.env` and database files. If a token ever reaches GitHub, reset it in the Developer Portal.

There are no automated tests yet.

## Licence

MIT
