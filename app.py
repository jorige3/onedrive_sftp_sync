from config import WATCH_FOLDER, ARCHIVE_DIR
from services.file_scanner import get_csv_files
from services.archive import archive_file
from utils.logger import logger


def main():

    logger.info("Application started")

    files = get_csv_files(WATCH_FOLDER)

    logger.info(
        f"Found {len(files)} CSV files"
    )

    for file in files:

        archived_path = archive_file(
            file,
            ARCHIVE_DIR
        )

        logger.info(
            f"Archived {archived_path.name}"
        )


if __name__ == "__main__":
    main()