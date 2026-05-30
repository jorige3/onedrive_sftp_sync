"""
Main application entry point.

Workflow:
1. Read configuration
2. Scan watch folder for CSV files
3. Skip already processed files
4. Archive new files
5. Mark files as processed
6. Log all actions
"""

from config import WATCH_FOLDER, ARCHIVE_DIR
from services.file_scanner import get_csv_files
from services.archive import archive_file
from repositories.upload_repository import (
    is_processed,
    mark_processed
)
from utils.logger import logger
from database.db import initialize_database


def main():
    """Run the file processing workflow."""

    logger.info("Application started")
    
    initialize_database()

    if not WATCH_FOLDER:
        logger.error("WATCH_FOLDER is not configured")
        return

    files = get_csv_files(WATCH_FOLDER)

    logger.info(f"Found {len(files)} CSV files")

    if not files:
        logger.info("No files to process")
        return
    
    if not client.file_exists(remote_path):
        raise Exception(
            f"Upload verification failed: {file.name}"
        )

    for file in files:
        try:
            if is_processed(file.name):
                logger.info(
                    f"Skipping duplicate file: {file.name}"
                )
                continue

            archived_path = archive_file(
                file,
                ARCHIVE_DIR
            )

            mark_processed(file.name)

            logger.info(
                f"Successfully archived: {archived_path.name}"
            )

        except Exception as error:
            logger.error(
                f"Failed to process {file.name}: {error}"
            )

    logger.info("Application completed")
    


if __name__ == "__main__":
    main()