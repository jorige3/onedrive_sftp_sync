from dotenv import load_dotenv
import os

load_dotenv()

WATCH_FOLDER = os.getenv("WATCH_FOLDER")

SFTP_HOST = os.getenv("SFTP_HOST")
SFTP_PORT = int(os.getenv("SFTP_PORT", 22))
SFTP_USERNAME = os.getenv("SFTP_USERNAME")
SFTP_PASSWORD = os.getenv("SFTP_PASSWORD")

REMOTE_DIR = os.getenv("REMOTE_DIR")

ARCHIVE_DIR = os.getenv("ARCHIVE_DIR")
LOG_FILE = os.getenv("LOG_FILE")