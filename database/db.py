import sqlite3
from pathlib import Path

DATABASE_FILE = "database/uploads.db"


def get_connection():
    return sqlite3.connect(DATABASE_FILE)


def column_exists(cursor, table_name, column_name):
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [row[1] for row in cursor.fetchall()]
    return column_name in columns


def initialize_database():
    Path("database").mkdir(exist_ok=True)

    conn = get_connection()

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
            ("retry_count", "ALTER TABLE uploads ADD COLUMN retry_count INTEGER DEFAULT 0"),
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