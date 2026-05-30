# OneDrive SFTP Sync

Automated file transfer system that monitors a local OneDrive synchronized folder and uploads CSV files to an SFTP server.

## Features

- CSV file detection
- SFTP upload
- File archiving
- Logging
- Duplicate protection
- Environment-based configuration

## Tech Stack

- Python
- Paramiko
- Python Dotenv

## Project Structure

```text
onedrive_sftp_sync/
├── app.py
├── config.py
├── services/
├── utils/
├── archive/
├── downloads/
├── logs/
└── tests/