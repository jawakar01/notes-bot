import os
import sys
import logging
from typing import Optional
from urllib.parse import urlparse

import discord
from discord.ext import commands
from dotenv import load_dotenv

from database import Database

# ---------------------------------------------------------
# Logging Configuration
# ---------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("discord_bot")

# ---------------------------------------------------------
# Environment & Setup
# ---------------------------------------------------------
load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN") or os.getenv("DISCORD_BOT_TOKEN")
COMMAND_PREFIX = os.getenv("COMMAND_PREFIX", "!")

if not TOKEN:
    logger.critical(
        "FATAL: Discord Bot Token not found! "
        "Please set DISCORD_TOKEN in your .env file or environment variables."
    )
    sys.exit(1)

# Initialize database manager
db = Database()

# ---------------------------------------------------------
# Bot Initialization
# ---------------------------------------------------------
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(
    command_prefix=COMMAND_PREFIX,
    intents=intents,
    help_command=None  # Custom help command implemented below
)


def is_valid_url(url: str) -> bool:
    """Checks if a string is a valid HTTP/HTTPS URL."""
    try:
        result = urlparse(url)
        return all([result.scheme in ("http", "https"), result.netloc])
    except ValueError:
        return False


# ---------------------------------------------------------
# Bot Lifecycle Hooks
# ---------------------------------------------------------
@bot.event
async def setup_hook():
    """Called before the bot starts processing events to set up async resources."""
    logger.info("Initializing database connection...")
    try:
        await db.initialize()
    except Exception as e:
        logger.critical(f"Failed to initialize database: {e}", exc_info=True)
        sys.exit(1)


@bot.event
async def on_ready():
    """Event triggered when bot is connected and ready."""
    logger.info("=" * 50)
    logger.info(f"Bot successfully logged in as: {bot.user} (ID: {bot.user.id})")
    logger.info(f"Connected to {len(bot.guilds)} server(s)")
    for guild in bot.guilds:
        logger.info(f" - {guild.name} (ID: {guild.id})")
    db_mode = "PostgreSQL" if db.is_postgres else f"SQLite ({db.sqlite_path})"
    logger.info(f"Database engine: {db_mode}")
    logger.info(f"Command prefix: '{COMMAND_PREFIX}'")
    logger.info("Ready to receive commands!")
    logger.info("=" * 50)

    # Set activity
    activity = discord.Activity(
        type=discord.ActivityType.listening,
        name=f"{COMMAND_PREFIX}notes | {COMMAND_PREFIX}help"
    )
    await bot.change_presence(activity=activity)


@bot.event
async def on_close():
    """Event triggered when bot is shutting down."""
    logger.info("Shutting down bot and closing database connections...")
    await db.close()


# ---------------------------------------------------------
# Core Commands
# ---------------------------------------------------------
@bot.command(name="notes", aliases=["note", "getnotes", "getnote"])
async def cmd_notes(ctx: commands.Context, subject_code: Optional[str] = None):
    """
    Looks up a subject code and provides its Google Drive link.
    Usage: !notes <subject_code>
    """
    if not subject_code:
        embed = discord.Embed(
            title="⚠️ Missing Subject Code",
            description=(
                f"Please specify a subject code to look up notes.\n\n"
                f"**Usage:** `{COMMAND_PREFIX}notes <subject_code>`\n"
                f"**Example:** `{COMMAND_PREFIX}notes DE`\n\n"
                f"Use `{COMMAND_PREFIX}listnotes` to see all available subjects."
            ),
            color=discord.Color.gold()
        )
        await ctx.send(embed=embed)
        return

    subject_code = subject_code.strip().upper()
    logger.info(f"User {ctx.author} requested notes for '{subject_code}'")

    note = await db.get_note(subject_code)

    if not note:
        embed = discord.Embed(
            title="❌ Notes Not Found",
            description=(
                f"No study notes were found for **{subject_code}**.\n\n"
                f"• Check your spelling or use `{COMMAND_PREFIX}listnotes` to see available subjects.\n"
                f"• Ask a server Administrator to add them using `{COMMAND_PREFIX}addsubject`."
            ),
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return

    embed = discord.Embed(
        title=f"📚 Study Notes: {note['subject_code']}",
        description=(
            f"Here is the study notes link for **{note['subject_code']}**:\n\n"
            f"🔗 **[Click here to open Google Drive]({note['link']})**\n\n"
            f"```\n{note['link']}\n```"
        ),
        color=discord.Color.blue()
    )
    embed.set_footer(text=f"Requested by {ctx.author.display_name}")
    await ctx.send(embed=embed)


@bot.command(name="addsubject", aliases=["setnote", "addnote"])
@commands.has_permissions(administrator=True)
async def cmd_addsubject(ctx: commands.Context, subject_code: str, link: str):
    """
    Adds a new subject note or updates an existing one.
    Restricted to Administrators.
    Usage: !addsubject <subject_code> <link>
    """
    subject_code = subject_code.strip().upper()
    link = link.strip()

    # URL Validation
    if not is_valid_url(link):
        embed = discord.Embed(
            title="⚠️ Invalid Link",
            description=(
                f"The provided link is not a valid URL.\n"
                f"Please ensure it starts with `http://` or `https://`.\n\n"
                f"**Example:**\n`{COMMAND_PREFIX}addsubject {subject_code} https://drive.google.com/...`"
            ),
            color=discord.Color.gold()
        )
        await ctx.send(embed=embed)
        return

    logger.info(f"Admin {ctx.author} adding/updating subject '{subject_code}'")

    is_update = await db.set_note(
        subject_code=subject_code,
        link=link,
        updated_by=str(ctx.author)
    )

    action = "Updated" if is_update else "Added"
    color = discord.Color.green()

    embed = discord.Embed(
        title=f"✅ Subject {action} Successfully",
        description=(
            f"**Subject:** `{subject_code}`\n"
            f"**Link:** [Open Link]({link})\n"
            f"**Action:** {'Updated existing subject notes' if is_update else 'Created new subject record'}"
        ),
        color=color
    )
    embed.set_footer(text=f"{action} by {ctx.author.display_name}")
    await ctx.send(embed=embed)


@bot.command(name="removesubject", aliases=["deletesubject", "delnote", "removenote"])
@commands.has_permissions(administrator=True)
async def cmd_removesubject(ctx: commands.Context, subject_code: str):
    """
    Removes a subject note from the database.
    Restricted to Administrators.
    Usage: !removesubject <subject_code>
    """
    subject_code = subject_code.strip().upper()
    logger.info(f"Admin {ctx.author} requested deletion of subject '{subject_code}'")

    deleted = await db.remove_note(subject_code)

    if deleted:
        embed = discord.Embed(
            title="🗑️ Subject Removed",
            description=f"Successfully removed notes for **{subject_code}** from the database.",
            color=discord.Color.green()
        )
        embed.set_footer(text=f"Removed by {ctx.author.display_name}")
        await ctx.send(embed=embed)
    else:
        embed = discord.Embed(
            title="❌ Subject Not Found",
            description=(
                f"Could not find **{subject_code}** in the database.\n"
                f"Use `{COMMAND_PREFIX}listnotes` to see all active subjects."
            ),
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)


@bot.command(name="listnotes", aliases=["noteslist", "subjects", "allnotes"])
async def cmd_listnotes(ctx: commands.Context):
    """
    Lists all available subjects and their links in the database.
    Usage: !listnotes
    """
    logger.info(f"User {ctx.author} requested list of all notes")

    notes = await db.list_notes()

    if not notes:
        embed = discord.Embed(
            title="📂 Study Notes Repository",
            description=(
                "There are currently no study notes saved in the database.\n\n"
                f"An Administrator can add notes using:\n"
                f"`{COMMAND_PREFIX}addsubject <subject_code> <google_drive_link>`"
            ),
            color=discord.Color.orange()
        )
        await ctx.send(embed=embed)
        return

    # Build formatted list
    lines = []
    for item in notes:
        code = item["subject_code"]
        link = item["link"]
        lines.append(f"• **`{code}`** — [View Notes]({link})")

    # Discord embeds have a 4096 char limit on description. Handle pagination/chunking if needed.
    chunks = []
    current_chunk = []
    current_len = 0

    for line in lines:
        if current_len + len(line) + 1 > 3500:
            chunks.append("\n".join(current_chunk))
            current_chunk = [line]
            current_len = len(line)
        else:
            current_chunk.append(line)
            current_len += len(line) + 1

    if current_chunk:
        chunks.append("\n".join(current_chunk))

    for idx, chunk in enumerate(chunks):
        title = f"📚 Available Study Notes ({len(notes)} Total)"
        if len(chunks) > 1:
            title += f" [Page {idx + 1}/{len(chunks)}]"

        embed = discord.Embed(
            title=title,
            description=chunk,
            color=discord.Color.purple()
        )
        embed.set_footer(
            text=f"Use {COMMAND_PREFIX}notes <subject_code> to get a specific link"
        )
        await ctx.send(embed=embed)


@bot.command(name="help", aliases=["commands"])
async def cmd_help(ctx: commands.Context):
    """
    Displays the help manual and usage instructions for the bot.
    """
    embed = discord.Embed(
        title="📖 Notes Bot - Command Guide",
        description="A Discord bot for distributing Google Drive study notes across subjects.",
        color=discord.Color.teal()
    )

    embed.add_field(
        name="👥 Student Commands",
        value=(
            f"**`{COMMAND_PREFIX}notes <subject_code>`**\n"
            f"Fetch the Google Drive link for a subject.\n"
            f"*Example:* `{COMMAND_PREFIX}notes DE`\n\n"
            f"**`{COMMAND_PREFIX}listnotes`**\n"
            f"View all available subjects and links in the database.\n\n"
            f"**`{COMMAND_PREFIX}help`**\n"
            f"Show this command guide."
        ),
        inline=False
    )

    embed.add_field(
        name="🛡️ Admin Commands (Administrator Permission Required)",
        value=(
            f"**`{COMMAND_PREFIX}addsubject <subject_code> <link>`**\n"
            f"Add a new subject or update an existing link.\n"
            f"*Example:* `{COMMAND_PREFIX}addsubject DE https://drive.google.com/...`\n\n"
            f"**`{COMMAND_PREFIX}removesubject <subject_code>`**\n"
            f"Delete a subject from the database.\n"
            f"*Example:* `{COMMAND_PREFIX}removesubject DE`"
        ),
        inline=False
    )

    embed.set_footer(text=f"Prefix: {COMMAND_PREFIX} | Study Notes Bot")
    await ctx.send(embed=embed)


# ---------------------------------------------------------
# Error Handling
# ---------------------------------------------------------
@bot.event
async def on_command_error(ctx: commands.Context, error: Exception):
    """Centralized error handler for bot commands."""

    # Ignore command not found to avoid spamming chat
    if isinstance(error, commands.CommandNotFound):
        return

    # User lacks required permissions (Administrator)
    if isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="🚫 Access Denied",
            description=(
                "You do not have permission to use this command.\n\n"
                "**Required Permission:** `Administrator`"
            ),
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        logger.warning(
            f"Permission denied: {ctx.author} tried running '{ctx.command}' in #{ctx.channel}"
        )
        return

    # Missing arguments (e.g. !addsubject without link)
    if isinstance(error, commands.MissingRequiredArgument):
        missing_param = error.param.name
        command_name = ctx.command.name if ctx.command else "command"

        if command_name == "addsubject":
            syntax = f"`{COMMAND_PREFIX}addsubject <subject_code> <link>`"
            example = f"`{COMMAND_PREFIX}addsubject DE https://drive.google.com/drive/folders/...`"
        elif command_name == "removesubject":
            syntax = f"`{COMMAND_PREFIX}removesubject <subject_code>`"
            example = f"`{COMMAND_PREFIX}removesubject DE`"
        elif command_name == "notes":
            syntax = f"`{COMMAND_PREFIX}notes <subject_code>`"
            example = f"`{COMMAND_PREFIX}notes DE`"
        else:
            syntax = f"`{COMMAND_PREFIX}{command_name}`"
            example = ""

        embed = discord.Embed(
            title="⚠️ Missing Required Information",
            description=(
                f"You forgot to provide the **`{missing_param}`** parameter.\n\n"
                f"**Syntax:** {syntax}\n"
                + (f"**Example:** {example}\n" if example else "") +
                f"\nUse `{COMMAND_PREFIX}help` for more information."
            ),
            color=discord.Color.gold()
        )
        await ctx.send(embed=embed)
        return

    # Bad argument
    if isinstance(error, commands.BadArgument):
        embed = discord.Embed(
            title="⚠️ Invalid Argument",
            description=f"One of the provided arguments was invalid: {error}",
            color=discord.Color.gold()
        )
        await ctx.send(embed=embed)
        return

    # Command ran in Direct Messages when it shouldn't
    if isinstance(error, commands.NoPrivateMessage):
        await ctx.send("❌ This command can only be used inside a Discord server.")
        return

    # Unexpected exceptions
    logger.error(
        f"Unhandled exception while executing '{ctx.message.content}' from {ctx.author}: {error}",
        exc_info=error
    )
    embed = discord.Embed(
        title="💥 Internal Error",
        description=(
            "An unexpected error occurred while executing this command. "
            "The error has been logged."
        ),
        color=discord.Color.dark_red()
    )
    await ctx.send(embed=embed)


# ---------------------------------------------------------
# Main Execution Entry Point
# ---------------------------------------------------------
if __name__ == "__main__":
    logger.info("Starting Discord Notes Bot...")
    bot.run(TOKEN)
