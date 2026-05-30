"""
Main application entry point.

Workflow:
1. Read configuration
2. Scan watch folder for CSV files
3. Upload files to SFTP
4. Archive processed files
5. Log results
"""

from config import WATCH_FOLDER
from services.file_scanner import get_csv_files

def main():
    print("OneDrive SFTP Sync Starting...")
    
    files = get_csv_files(WATCH_FOLDER)

    print(f"Found {len(files)} CSV files")

    for file in files:
        print(file.name)


if __name__ == "__main__":
    main()