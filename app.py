from config import WATCH_FOLDER, ARCHIVE_DIR
from services.file_scanner import get_csv_files
from services.archive import archive_file


def main():

    print("OneDrive SFTP Sync Starting...")

    files = get_csv_files(WATCH_FOLDER)

    print(f"Found {len(files)} CSV files")

    for file in files:

        archived_path = archive_file(
            file,
            ARCHIVE_DIR
        )

        print(
            f"Archived: {archived_path.name}"
        )


if __name__ == "__main__":
    main()