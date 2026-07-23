# OneDrive to SFTP Sync Tool

A robust, secure, and production-ready Python utility designed to synchronize CSV files from a watch folder (e.g., a local OneDrive folder) to a remote SFTP server with comprehensive upload verification, transaction safety, SQLite state tracking, and local archiving.

## Problem Solved

When using cloud storage directories (such as local OneDrive synced folders) to ingest data, teams often need a safe pipeline to transfer files to external SFTP endpoints. This utility provides a reliable transfer bridge that:
- **Ensures Data Integrity**: Verifies file existence on the remote server after upload before local files are archived.
- **Prevents Duplicate Processing**: Tracks successfully processed files in an SQLite database.
- **Isolates Failures**: Errors in processing a specific file are logged and isolated, allowing subsequent files to continue uploading.
- **Supports Key-based Authentication**: Connects using either passwords or private SSH keys safely.

## Architecture & Workflow

```mermaid
graph TD
    A[Start Sync Job] --> B[Load & Validate Configuration]
    B --> C[Initialize/Migrate SQLite DB]
    C --> D[Scan WATCH_FOLDER for CSVs]
    D --> E{Any CSV Files Found?}
    E -- No --> F[Log & Exit 0]
    E -- Yes --> G[Filter Out Duplicate Successful Files]
    G --> H{Any Unprocessed Files?}
    H -- No --> I[Log & Exit 0]
    H -- Yes --> J[Connect to SFTP Server]
    J --> K[For each CSV File]
    K --> L[Upload File to Remote Dir]
    L --> M{Verify File Exists on Remote?}
    M -- No --> N[Log Failure & Record in DB]
    M -- Yes --> O[Archive Local File]
    O --> P[Record Success in DB]
    P --> Q[Next File...]
    Q --> R[Disconnect cleanly]
    R --> S[Exit with count of failed files]
```

### The Synchronization Pipeline
1. **Load Config**: Read and validate `.env` configuration.
2. **Scan Folder**: List all `.csv` files inside the monitored `WATCH_FOLDER`.
3. **Database Check**: Skip any file that is already recorded in the SQLite database with `SUCCESS` status.
4. **SFTP Connect**: Open connection using Paramiko (`SSHClient`).
5. **Upload & Verify**: For each file, upload to the remote folder, and check `client.file_exists` to verify successful transfer.
6. **Local Archive**: Move the source file to the configured `ARCHIVE_DIR` only if upload verification is successful.
7. **Database Commit**: Write a success status to the SQLite tracking database.
8. **Error Recovery**: If upload, verification, or archiving fails, record the status as `FAILED` along with the error message in the SQLite database to assist debugging.

## Prerequisites

- **Python**: `>=3.11`
- **uv**: Modern, ultra-fast Python package and project manager (recommended) or standard Python virtual environment tool.

## Installation with `uv`

1. Clone the repository:
   ```bash
   git clone git@github.com:kishorejorige/onedrive_sftp_sync.git
   cd onedrive_sftp_sync
   ```

2. Initialize and sync environment dependencies:
   ```bash
   uv sync --dev
   ```

## Configuration & Environment Setup

Copy the example configuration to `.env` and fill in your connection credentials:
```bash
cp .env.example .env
```

### Configuration Reference

| Key | Description | Required | Default |
| --- | --- | --- | --- |
| `WATCH_FOLDER` | Path to the local folder monitored for new CSV files | Yes | - |
| `ARCHIVE_DIR` | Path to the local archive folder for processed files | Yes | - |
| `SFTP_HOST` | Hostname or IP address of the SFTP server | Yes | - |
| `SFTP_PORT` | Port of the SFTP server | Yes | `22` |
| `SFTP_USERNAME` | Username for SFTP authentication | Yes | - |
| `SFTP_PASSWORD` | Password for authentication | Optional* | - |
| `SFTP_PRIVATE_KEY_PATH` | Path to the private SSH key file | Optional* | - |
| `SFTP_PRIVATE_KEY_PASSPHRASE` | Passphrase to decrypt the private SSH key | No | - |
| `SFTP_REMOTE_DIR` | Target folder on the SFTP server | Yes | - |
| `DATABASE_PATH` | Filepath of the SQLite tracking database | No | `database/uploads.db` |
| `LOG_FILE` | Filepath to write application logs | No | Logs to stdout/stderr |

*\*Either `SFTP_PASSWORD` or `SFTP_PRIVATE_KEY_PATH` must be provided.*

## Safety and Privacy

- **No Silently Disabled Host Key Checking**: By default, the SFTP Client loads host keys from the system (`load_system_host_keys()`) and uses the strict `RejectPolicy()` for unknown host keys. Make sure your server's host key is present in your system `~/.ssh/known_hosts` file.
- **Secrets Protection**: The `.env` file containing passwords and credentials is listed in `.gitignore` to prevent leakage to source control.
- **SQL Injection Prevention**: All SQLite queries are fully parameterized.

## Running Locally

Run the tool using `uv`:
```bash
uv run python app.py
```
Or use the installed console script:
```bash
uv run onedrive-sftp-sync
```

## Running Tests and Linter

This project utilizes `pytest` for automated test suites (using mocked SFTP servers for testing safety) and `ruff` for code quality checks.

- **Run all unit tests**:
  ```bash
  uv run pytest
  ```
- **Run the linter checks**:
  ```bash
  uv run ruff check .
  ```

## Manual SFTP Connectivity Verification

To safely test your actual SFTP server connectivity and authentication independent of watch-folders and database scanning, run:
```bash
uv run python scripts/manual_sftp_check.py
```
This script will load your `.env` settings, attempt to authenticate, list remote directory contents, upload a safe dummy test file (`test_upload.csv`), verify its existence, and cleanly disconnect.

## Generated Folders and Files

During execution, the tool creates the following assets (if not already existing):
- `database/`: Folder containing tracking database file `uploads.db` (ignored by Git).
- `logs/`: Directory for log output (if `LOG_FILE` is configured).
- `archive/`: Directory containing processed and archived local files (ignored by Git).

## Failure Behavior

- **Configuration Errors**: Immediately exits with code `1`.
- **SFTP Server Offline**: If the connection fails entirely, all scanned files are marked as `FAILED` in the SQLite tracking table with the connection error message. The application returns the number of failures.
- **Single File Transfer Errors**: If a specific file fails verification or archiving, it is logged and marked `FAILED` in the SQLite database. The utility continues transferring remaining files.

## Limitations

- **Watch Folder Subdirectories**: The scanner currently watches a flat list of CSV files in the configured folder and does not recursively scan subdirectories.
- **File Locks**: It is assumed that files placed in the watch folder are fully written. If files are partially written, standard file locking should be set up on the watch folder externally.

## License

This project is licensed under the MIT License.

## Author

**Kishore Kumar**<br>
*Python Developer*<br>
GitHub: [kishorejorige](https://github.com/kishorejorige)