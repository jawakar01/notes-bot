# 📚 Discord Notes Bot

A production-ready Discord bot built in Python with [`discord.py`](https://github.com/Rapptz/discord.py) to manage and distribute Google Drive links for university/study notes. Designed for easy deployment to **Railway** and persistence via **PostgreSQL** or **persistent SQLite**.

---

## 🚀 Features

- **Instant Note Lookup (`!notes <subject_code>`)**: Fetch Google Drive links for subjects with a clean, clickable Discord embed. Case-insensitive lookup (e.g. `de`, `DE`, `De` all work).
- **Admin Management (`!addsubject` & `!removesubject`)**: Server Administrators can add, update, and remove subject links directly from Discord chat.
- **Subject Directory (`!listnotes`)**: Displays a neat, paginated catalog of all registered subjects and links.
- **Interactive Help Menu (`!help`)**: Built-in guide detailing command usage and permission levels.
- **Enterprise Error Handling & Logging**: Fully handled command arguments, invalid links, access denial, and structured logging using Python's `logging` module.
- **Flexible Database Architecture**:
  - Automatically connects to **PostgreSQL** when `DATABASE_URL` is configured (Railway default).
  - Automatically falls back to **SQLite** (e.g. `notes.db` or a persistent volume mount `/data/notes.db`).
- **Security-First**: Strict `.gitignore` policy, zero hardcoded credentials, and Administrator permission enforcement on modifying commands.

---

## 📋 Command Reference

| Command | Arguments | Permissions | Description |
| :--- | :--- | :--- | :--- |
| `!notes` | `<subject_code>` | Everyone | Looks up the subject code and posts the Google Drive link. |
| `!listnotes` | None | Everyone | Lists all registered subjects in the database. |
| `!addsubject` | `<subject_code> <link>` | **Administrator** | Adds a new subject or updates an existing link. |
| `!removesubject` | `<subject_code>` | **Administrator** | Deletes a subject from the database. |
| `!help` | None | Everyone | Shows the interactive help manual. |

> **Note:** The default prefix is `!`, but you can customize it via the `COMMAND_PREFIX` environment variable.

---

## 🛠️ Prerequisites

- Python 3.10+ installed locally.
- A Discord Bot Application from the [Discord Developer Portal](https://discord.com/developers/applications).
- A [Railway](https://railway.app) account (for deployment).

---

## 🤖 Step 1: Discord Bot Setup

1. Go to the [Discord Developer Portal](https://discord.com/developers/applications).
2. Click **New Application** and give your bot a name (e.g., `StudyNotesBot`).
3. In the left sidebar, navigate to **Bot**:
   - Click **Reset Token** to generate a new bot token. **Copy this token** (you will need it for `DISCORD_TOKEN`).
   - Under **Privileged Gateway Intents**, turn **ON** the switch for:
     - ✅ **Message Content Intent** *(CRITICAL: required for prefix commands to read message text)*.
   - Click **Save Changes**.
4. In the left sidebar, navigate to **OAuth2 ➔ URL Generator**:
   - Under **Scopes**, check `bot`.
   - Under **Bot Permissions**, check:
     - `Send Messages`
     - `Embed Links`
     - `Read Message History`
     - `View Channels`
     - *(Optional: `Administrator` for full management)*
   - Copy the generated URL at the bottom and paste it into your browser to invite the bot to your Discord server.

---

## 💻 Step 2: Local Development Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-username/notes-bot.git
   cd notes-bot
   ```

2. **Create and activate a virtual environment:**
   ```bash
   # Windows (PowerShell)
   python -m venv venv
   .\venv\Scripts\Activate.ps1

   # Linux / macOS
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   - Copy `.env.example` to `.env`:
     ```bash
     cp .env.example .env
     ```
   - Open `.env` and configure your credentials:
     ```env
     DISCORD_TOKEN=your_copied_bot_token_here
     COMMAND_PREFIX=!
     # Leave DATABASE_URL blank to test with local SQLite
     DATABASE_URL=
     SQLITE_PATH=notes.db
     ```

5. **Run the bot:**
   ```bash
   python bot.py
   ```
   You should see confirmation logs in your terminal:
   ```text
   2026-10-13 20:30:00 [INFO] discord_bot: Connected to SQLite database at 'notes.db'...
   2026-10-13 20:30:01 [INFO] discord_bot: Bot successfully logged in as: StudyNotesBot#1234
   2026-10-13 20:30:01 [INFO] discord_bot: Ready to receive commands!
   ```

---

## 🚂 Step 3: Deploying to Railway

The bot is structured for seamless deployment using Railway's GitHub integration.

### Option A: Using Railway PostgreSQL (Recommended)

1. **Push your code to GitHub:**
   ```bash
   git init
   git add .
   git commit -m "Initial commit of Discord Notes Bot"
   git branch -M main
   git remote add origin https://github.com/your-username/notes-bot.git
   git push -u origin main
   ```
   *(Ensure `.env` was NOT added! Check with `git status`)*

2. **Create a New Project on Railway:**
   - Go to your [Railway Dashboard](https://railway.app/).
   - Click **New Project** ➔ **Deploy from GitHub repo**.
   - Select your `notes-bot` repository.

3. **Add a PostgreSQL Database:**
   - In your Railway project canvas, click **Create** / **New Service** ➔ **Database** ➔ **Add PostgreSQL**.
   - Railway will provision a managed Postgres instance and generate a `DATABASE_URL` variable.

4. **Connect Database to your Bot Service:**
   - Select your bot service ➔ **Variables** tab.
   - Click **Add Variable** ➔ **Reference Variable** ➔ select `DATABASE_URL` from the Postgres service.
   - Add your Discord bot token:
     - `DISCORD_TOKEN` = `your_discord_bot_token_here`
     - `COMMAND_PREFIX` = `!` (optional, defaults to `!`)

5. **Verify Procfile Execution:**
   - Railway reads `Procfile` (`worker: python bot.py`) automatically.
   - In your bot service settings, make sure the service is running as a **Worker**.
   - Check the **Deploy Logs** to see the bot connect and log in!

---

### Option B: Using SQLite with Railway Persistent Volume

If you prefer SQLite over PostgreSQL:

1. In your bot service on Railway, navigate to **Variables**:
   - Set `DISCORD_TOKEN` = `your_discord_bot_token_here`
   - Set `SQLITE_PATH` = `/data/notes.db`
2. Navigate to **Volumes** in your bot service settings:
   - Click **Add Volume**.
   - Set the mount path to `/data`.
3. Railway will mount a persistent disk at `/data`, preserving your `notes.db` file across redeploys and restarts.

---

## 🔒 Security Best Practices

1. **Never commit `.env` or database files**:
   - `.gitignore` is pre-configured to strictly omit `.env`, `.env.*`, `*.db`, `*.sqlite*`, and `__pycache__/`.
2. **Discord Token Safety**:
   - If you ever accidentally commit your token, Discord will immediately invalidate it. Reset it in the Developer Portal immediately.
3. **Role Security**:
   - Only users with the Discord **Administrator** permission can run `!addsubject` and `!removesubject`. Other users receive a clear "Access Denied" message.

---

## ❓ Troubleshooting

| Issue | Likely Cause | Solution |
| :--- | :--- | :--- |
| `discord.errors.PrivilegedIntentsError` | Privileged intents not enabled | Go to Discord Developer Portal ➔ Bot ➔ Enable **Message Content Intent**. |
| `FATAL: Discord Bot Token not found!` | Missing environment variable | Ensure `DISCORD_TOKEN` is set in your `.env` or Railway environment variables. |
| Bot doesn't reply to commands | Missing permissions or prefix error | Check that the bot has `Send Messages` & `Embed Links` in the channel and that you're using `!` prefix. |
| Database connection error on Railway | Missing `DATABASE_URL` | Check the Variables tab on Railway and ensure `DATABASE_URL` references the PostgreSQL service. |

---

## 📄 License
This project is licensed under the MIT License.
