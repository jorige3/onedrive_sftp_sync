from pathlib import Path
from typing import Any

from database.db import get_connection


def is_processed(filename: str, db_path: Path | None = None) -> bool:
    """
    Check if a file has already been successfully processed.
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT filename
            FROM uploads
            WHERE filename = ? AND status = ?
            """,
            (filename, "SUCCESS"),
        )
        result = cursor.fetchone()
        return result is not None
    finally:
        conn.close()


def mark_processed(
    filename: str,
    remote_path: str | None = None,
    file_size: int | None = None,
    status: str = "SUCCESS",
    error_message: str | None = None,
    db_path: Path | None = None,
) -> None:
    """
    Mark a file as processed (either SUCCESS or FAILED) in the database.
    Increments retry count if updating an existing failed entry.
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT retry_count FROM uploads WHERE filename = ?", (filename,)
        )
        row = cursor.fetchone()

        if row is not None:
            retry_count = row[0]
            if status == "FAILED":
                retry_count += 1

            cursor.execute(
                """
                UPDATE uploads
                SET status = ?,
                    remote_path = ?,
                    file_size = ?,
                    retry_count = ?,
                    error_message = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE filename = ?
                """,
                (status, remote_path, file_size, retry_count, error_message, filename),
            )
        else:
            cursor.execute(
                """
                INSERT INTO uploads (
                    filename,
                    status,
                    remote_path,
                    file_size,
                    retry_count,
                    error_message,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (filename, status, remote_path, file_size, 0, error_message),
            )
        conn.commit()
    finally:
        conn.close()


def list_processed(db_path: Path | None = None) -> list[dict[str, Any]]:
    """
    List all successfully processed files.
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT filename, remote_path, file_size, status, created_at, updated_at
            FROM uploads
            WHERE status = ?
            """,
            ("SUCCESS",),
        )
        columns = [col[0] for col in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    finally:
        conn.close()