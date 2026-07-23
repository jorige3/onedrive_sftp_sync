import sys

from config import Config
from database.db import initialize_database
from repositories.upload_repository import is_processed, mark_processed
from services.archive import archive_file
from services.file_scanner import get_csv_files
from services.sftp import SFTPClient
from utils.logger import logger, setup_logger


def main(env_dict: dict[str, str] | None = None) -> int:
    """
    Run the watch-folder to SFTP synchronization workflow.

    Workflow:
    1. Load and validate configuration.
    2. Initialize/migrate SQLite database.
    3. Scan watch folder for CSV files.
    4. Filter out duplicate (already successfully processed) files.
    5. Connect to SFTP server.
    6. Process each file: upload, verify remote presence, archive locally, record in DB.
    7. Cleanly disconnect.

    Returns:
        int: Number of files that failed to process.
    """
    try:
        config = Config(env_dict)
    except Exception as e:
        setup_logger(None)
        logger.error(f"Configuration validation failed: {e}")
        return 1

    setup_logger(config.LOG_FILE)
    logger.info("OneDrive SFTP Sync started")

    try:
        initialize_database(config.DATABASE_PATH)
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        return 1

    try:
        files = get_csv_files(config.WATCH_FOLDER)
    except Exception as e:
        logger.error(f"Failed to scan watch folder: {e}")
        return 1

    logger.info(f"Found {len(files)} CSV files in watch folder")
    if not files:
        logger.info("No files to process")
        return 0

    files_to_process = []
    for file in files:
        try:
            if is_processed(file.name, config.DATABASE_PATH):
                logger.info(f"Skipping duplicate processed file: {file.name}")
            else:
                files_to_process.append(file)
        except Exception as e:
            logger.error(f"Error checking database status for {file.name}: {e}")

    if not files_to_process:
        logger.info(
            "All files in watch folder have already been successfully processed"
        )
        return 0

    failures = 0
    try:
        with SFTPClient(
            host=config.SFTP_HOST,
            port=config.SFTP_PORT,
            username=config.SFTP_USERNAME,
            password=config.SFTP_PASSWORD,
            private_key_path=config.SFTP_PRIVATE_KEY_PATH,
            private_key_passphrase=config.SFTP_PRIVATE_KEY_PASSPHRASE,
        ) as client:
            for file in files_to_process:
                remote_path = f"{config.SFTP_REMOTE_DIR.rstrip('/')}/{file.name}"
                file_size = None
                try:
                    file_size = file.stat().st_size

                    # Step 1: Upload to SFTP
                    client.upload_file(file, remote_path)

                    # Step 2: Verify upload presence on remote server
                    if not client.file_exists(remote_path):
                        raise RuntimeError(
                            f"Upload verification failed. "
                            f"File '{file.name}' not found on remote server."
                        )

                    # Step 3: Archive the local file
                    archived_path = archive_file(file, config.ARCHIVE_DIR)

                    # Step 4: Record success in database
                    mark_processed(
                        filename=file.name,
                        remote_path=remote_path,
                        file_size=file_size,
                        status="SUCCESS",
                        db_path=config.DATABASE_PATH,
                    )
                    logger.info(
                        f"Successfully synced, verified, and archived: "
                        f"{file.name} -> {archived_path.name}"
                    )

                except Exception as error:
                    failures += 1
                    logger.error(f"Failed to process file '{file.name}': {error}")
                    try:
                        mark_processed(
                            filename=file.name,
                            remote_path=remote_path,
                            file_size=file_size,
                            status="FAILED",
                            error_message=str(error),
                            db_path=config.DATABASE_PATH,
                        )
                    except Exception as db_err:
                        logger.error(
                            f"Failed to record execution failure to database "
                            f"for '{file.name}': {db_err}"
                        )
    except Exception as sftp_err:
        logger.error(f"SFTP Connection/Lifecycle failure: {sftp_err}")
        # Mark all pending files as failed since SFTP could not connect
        for file in files_to_process:
            failures += 1
            remote_path = f"{config.SFTP_REMOTE_DIR.rstrip('/')}/{file.name}"
            try:
                file_size = file.stat().st_size if file.exists() else None
                mark_processed(
                    filename=file.name,
                    remote_path=remote_path,
                    file_size=file_size,
                    status="FAILED",
                    error_message=f"SFTP lifecycle error: {sftp_err}",
                    db_path=config.DATABASE_PATH,
                )
            except Exception as db_err:
                logger.error(
                    f"Failed to write connection failure status to DB "
                    f"for '{file.name}': {db_err}"
                )

    logger.info(f"OneDrive SFTP Sync completed. Total failures: {failures}")
    return failures


if __name__ == "__main__":
    sys.exit(main())