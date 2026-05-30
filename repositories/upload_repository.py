from database.db import get_connection


def is_processed(filename):

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT filename
        FROM uploads
        WHERE filename = ?
        """,
        (filename,)
    )

    result = cursor.fetchone()

    conn.close()

    return result is not None


def mark_processed(filename):

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO uploads (
            filename,
            status
        )
        VALUES (?, ?)
        """,
        (
            filename,
            "SUCCESS"
        )
    )

    conn.commit()
    conn.close()