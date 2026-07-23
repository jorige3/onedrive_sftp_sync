import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv


def get_db_path() -> Path:
    """Resolve the SQLite database filepath from the environment."""
    load_dotenv()
    db_path = (
        os.getenv("DATABASE_PATH")
        or os.getenv("DATABASE_FILE")
        or "database/uploads.db"
    )
    return Path(db_path)


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Get a connection to the SQLite database."""
    path = db_path or get_db_path()
    if path != Path(":memory:"):
        path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(path)


def column_exists(cursor: sqlite3.Cursor, table_name: str, column_name: str) -> bool:
    """Check if a column exists in a database table."""
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [row[1] for row in cursor.fetchall()]
    return column_name in columns


def initialize_database(db_path: Path | None = None) -> None:
    """Initialize database tables and run necessary migrations."""
    path = db_path or get_db_path()
    if path != Path(":memory:"):
        path.parent.mkdir(parents=True, exist_ok=True)

    conn = get_connection(path)

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS uploads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT UNIQUE NOT NULL,
                status TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        migrations = [
            ("remote_path", "ALTER TABLE uploads ADD COLUMN remote_path TEXT"),
            ("file_size", "ALTER TABLE uploads ADD COLUMN file_size INTEGER"),
            (
                "retry_count",
                "ALTER TABLE uploads ADD COLUMN retry_count INTEGER DEFAULT 0",
            ),
            ("error_message", "ALTER TABLE uploads ADD COLUMN error_message TEXT"),
            ("updated_at", "ALTER TABLE uploads ADD COLUMN updated_at TIMESTAMP"),
        ]

        for column_name, sql in migrations:
            if not column_exists(cursor, "uploads", column_name):
                cursor.execute(sql)

        conn.commit()

    finally:
        conn.close()


if __name__ == "__main__":
    initialize_database()
    print("Database initialized successfully.")