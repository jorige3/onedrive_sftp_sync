#!/usr/bin/env python3
"""
Manual integration check script for verifying real SFTP connectivity.
Usage:
    uv run python scripts/manual_sftp_check.py
"""

import sys
from pathlib import Path

from config import Config, ConfigError
from services.sftp import SFTPClient
from utils.logger import logger, setup_logger


def main() -> int:
    setup_logger(None)  # Log to stdout/stderr
    logger.info("Starting manual SFTP connectivity check...")

    try:
        config = Config()
    except ConfigError as err:
        logger.error(f"Configuration validation failed: {err}")
        logger.error("Please ensure your .env file is set up correctly.")
        return 1

    logger.info(f"Connecting to SFTP server: {config.SFTP_HOST}:{config.SFTP_PORT}")
    try:
        with SFTPClient(
            host=config.SFTP_HOST,
            port=config.SFTP_PORT,
            username=config.SFTP_USERNAME,
            password=config.SFTP_PASSWORD,
            private_key_path=config.SFTP_PRIVATE_KEY_PATH,
            private_key_passphrase=config.SFTP_PRIVATE_KEY_PASSPHRASE,
        ) as client:
            logger.info("SFTP Client connected successfully!")
            
            # List remote home directory
            logger.info("Listing files in remote directory...")
            files = client.sftp.listdir(".")
            logger.info(f"Found remote files: {files}")

            # Upload dummy test file
            temp_file = Path("test_upload.csv")
            temp_file.write_text("id,value\n1,test\n", encoding="utf-8")
            
            remote_path = f"{config.SFTP_REMOTE_DIR.rstrip('/')}/{temp_file.name}"
            logger.info(f"Uploading mock file to: {remote_path}...")
            client.upload_file(temp_file, remote_path)
            
            # Verify file exists on remote
            if client.file_exists(remote_path):
                logger.info("Upload verification SUCCESS: Remote file exists.")
            else:
                logger.error(
                    "Upload verification FAILED: File not found on remote server."
                )

            # Clean up local dummy file
            if temp_file.exists():
                temp_file.unlink()
                logger.info("Cleaned up local dummy file.")

    except Exception as e:
        logger.error(f"Manual check failed with error: {e}")
        return 1

    logger.info("Manual SFTP check finished successfully!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
