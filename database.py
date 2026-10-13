import os
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime

logger = logging.getLogger("discord_bot.database")

# Try importing asyncpg for PostgreSQL support
try:
    import asyncpg
    HAS_ASYNCPG = True
except ImportError:
    HAS_ASYNCPG = False

# Try importing aiosqlite for SQLite support
try:
    import aiosqlite
    HAS_AIOSQLITE = True
except ImportError:
    HAS_AIOSQLITE = False


class Database:
    """
    Unified database manager supporting both PostgreSQL (via asyncpg)
    and SQLite (via aiosqlite). Automatically selects PostgreSQL if
    DATABASE_URL is provided, otherwise falls back to SQLite.
    """

    def __init__(self):
        self.db_url: Optional[str] = os.getenv("DATABASE_URL")
        self.sqlite_path: str = os.getenv("SQLITE_PATH", "notes.db")
        self.is_postgres: bool = False
        self.pg_pool: Optional[Any] = None
        self.sqlite_conn: Optional[Any] = None

    async def initialize(self) -> None:
        """Initializes database connection and creates required schema."""
        if self.db_url:
            # Fix Railway postgres URL format if needed (postgres:// -> postgresql://)
            normalized_url = self.db_url
            if normalized_url.startswith("postgres://"):
                normalized_url = "postgresql://" + normalized_url[len("postgres://"):]

            if not HAS_ASYNCPG:
                raise RuntimeError(
                    "DATABASE_URL is provided but 'asyncpg' is not installed. "
                    "Please install asyncpg or check requirements.txt."
                )

            logger.info("Connecting to PostgreSQL database...")
            self.is_postgres = True
            self.pg_pool = await asyncpg.create_pool(dsn=normalized_url)

            async with self.pg_pool.acquire() as conn:
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS notes (
                        subject_code VARCHAR(50) PRIMARY KEY,
                        link TEXT NOT NULL,
                        updated_by VARCHAR(100),
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
            logger.info("PostgreSQL database initialized successfully.")
        else:
            if not HAS_AIOSQLITE:
                raise RuntimeError(
                    "DATABASE_URL not set and 'aiosqlite' is not installed. "
                    "Please install aiosqlite or check requirements.txt."
                )

            # Ensure directory for SQLite exists if specified (e.g., /data/notes.db)
            db_dir = os.path.dirname(self.sqlite_path)
            if db_dir:
                os.makedirs(db_dir, exist_ok=True)

            logger.info(f"Connecting to SQLite database at '{self.sqlite_path}'...")
            self.is_postgres = False
            self.sqlite_conn = await aiosqlite.connect(self.sqlite_path)
            self.sqlite_conn.row_factory = aiosqlite.Row

            await self.sqlite_conn.execute("""
                CREATE TABLE IF NOT EXISTS notes (
                    subject_code TEXT PRIMARY KEY,
                    link TEXT NOT NULL,
                    updated_by TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            await self.sqlite_conn.commit()
            logger.info("SQLite database initialized successfully.")

    async def get_note(self, subject_code: str) -> Optional[Dict[str, Any]]:
        """
        Retrieves a note by its subject code (case-insensitive lookup).
        """
        clean_code = subject_code.strip().upper()

        if self.is_postgres:
            async with self.pg_pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT subject_code, link, updated_by, updated_at FROM notes WHERE UPPER(subject_code) = UPPER($1);",
                    clean_code
                )
                if row:
                    return {
                        "subject_code": row["subject_code"],
                        "link": row["link"],
                        "updated_by": row["updated_by"],
                        "updated_at": row["updated_at"]
                    }
                return None
        else:
            async with self.sqlite_conn.execute(
                "SELECT subject_code, link, updated_by, updated_at FROM notes WHERE UPPER(subject_code) = UPPER(?);",
                (clean_code,)
            ) as cursor:
                row = await cursor.fetchone()
                if row:
                    return {
                        "subject_code": row["subject_code"],
                        "link": row["link"],
                        "updated_by": row["updated_by"],
                        "updated_at": row["updated_at"]
                    }
                return None

    async def set_note(self, subject_code: str, link: str, updated_by: str) -> bool:
        """
        Adds or updates a subject note.
        Returns True if the note was updated, False if it was newly created.
        """
        clean_code = subject_code.strip().upper()
        clean_link = link.strip()
        clean_author = updated_by.strip()

        existing = await self.get_note(clean_code)
        is_update = existing is not None

        if self.is_postgres:
            async with self.pg_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO notes (subject_code, link, updated_by, updated_at)
                    VALUES ($1, $2, $3, CURRENT_TIMESTAMP)
                    ON CONFLICT (subject_code)
                    DO UPDATE SET
                        link = EXCLUDED.link,
                        updated_by = EXCLUDED.updated_by,
                        updated_at = CURRENT_TIMESTAMP;
                """, clean_code, clean_link, clean_author)
        else:
            await self.sqlite_conn.execute("""
                INSERT INTO notes (subject_code, link, updated_by, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT (subject_code)
                DO UPDATE SET
                    link = excluded.link,
                    updated_by = excluded.updated_by,
                    updated_at = CURRENT_TIMESTAMP;
            """, (clean_code, clean_link, clean_author))
            await self.sqlite_conn.commit()

        return is_update

    async def remove_note(self, subject_code: str) -> bool:
        """
        Deletes a subject note from the database.
        Returns True if deleted, False if subject was not found.
        """
        clean_code = subject_code.strip().upper()

        if self.is_postgres:
            async with self.pg_pool.acquire() as conn:
                result = await conn.execute(
                    "DELETE FROM notes WHERE UPPER(subject_code) = UPPER($1);",
                    clean_code
                )
                # result string like 'DELETE 1' or 'DELETE 0'
                try:
                    deleted_count = int(result.split()[-1])
                    return deleted_count > 0
                except (ValueError, IndexError):
                    return False
        else:
            cursor = await self.sqlite_conn.execute(
                "DELETE FROM notes WHERE UPPER(subject_code) = UPPER(?);",
                (clean_code,)
            )
            await self.sqlite_conn.commit()
            return cursor.rowcount > 0

    async def list_notes(self) -> List[Dict[str, Any]]:
        """
        Retrieves all subjects and their links ordered alphabetically.
        """
        if self.is_postgres:
            async with self.pg_pool.acquire() as conn:
                rows = await conn.fetch(
                    "SELECT subject_code, link, updated_by, updated_at FROM notes ORDER BY subject_code ASC;"
                )
                return [
                    {
                        "subject_code": r["subject_code"],
                        "link": r["link"],
                        "updated_by": r["updated_by"],
                        "updated_at": r["updated_at"]
                    }
                    for r in rows
                ]
        else:
            async with self.sqlite_conn.execute(
                "SELECT subject_code, link, updated_by, updated_at FROM notes ORDER BY subject_code ASC;"
            ) as cursor:
                rows = await cursor.fetchall()
                return [
                    {
                        "subject_code": r["subject_code"],
                        "link": r["link"],
                        "updated_by": r["updated_by"],
                        "updated_at": r["updated_at"]
                    }
                    for r in rows
                ]

    async def close(self) -> None:
        """Closes all active database connections."""
        if self.is_postgres and self.pg_pool:
            await self.pg_pool.close()
            logger.info("PostgreSQL connection pool closed.")
        elif self.sqlite_conn:
            await self.sqlite_conn.close()
            logger.info("SQLite connection closed.")
