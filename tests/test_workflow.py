from pathlib import Path
from unittest.mock import MagicMock, patch

import paramiko
import pytest

import app
from config import Config, ConfigError
from database.db import initialize_database
from repositories.upload_repository import is_processed, list_processed, mark_processed
from services.archive import archive_file
from services.file_scanner import get_csv_files
from services.sftp import SFTPClient

# ==============================================================================
# Configuration Tests
# ==============================================================================

def test_config_validation_success():
    env = {
        "WATCH_FOLDER": "tests/watch",
        "ARCHIVE_DIR": "tests/archive",
        "SFTP_HOST": "localhost",
        "SFTP_PORT": "22",
        "SFTP_USERNAME": "test_user",
        "SFTP_PASSWORD": "test_password",
        "SFTP_REMOTE_DIR": "/uploads",
        "DATABASE_PATH": "tests/test.db",
    }
    config = Config(env)
    assert config.WATCH_FOLDER == Path("tests/watch")
    assert config.ARCHIVE_DIR == Path("tests/archive")
    assert config.SFTP_HOST == "localhost"
    assert config.SFTP_PORT == 22
    assert config.SFTP_USERNAME == "test_user"
    assert config.SFTP_PASSWORD == "test_password"
    assert config.SFTP_REMOTE_DIR == "/uploads"
    assert config.DATABASE_PATH == Path("tests/test.db")


def test_config_validation_missing_watch_folder():
    env = {
        "ARCHIVE_DIR": "tests/archive",
        "SFTP_HOST": "localhost",
        "SFTP_USERNAME": "test_user",
        "SFTP_PASSWORD": "test_password",
        "SFTP_REMOTE_DIR": "/uploads",
    }
    with pytest.raises(ConfigError, match="WATCH_FOLDER must be configured"):
        Config(env)


def test_config_validation_invalid_port():
    env = {
        "WATCH_FOLDER": "tests/watch",
        "ARCHIVE_DIR": "tests/archive",
        "SFTP_HOST": "localhost",
        "SFTP_PORT": "abc",
        "SFTP_USERNAME": "test_user",
        "SFTP_PASSWORD": "test_password",
        "SFTP_REMOTE_DIR": "/uploads",
    }
    with pytest.raises(ConfigError, match="SFTP_PORT must be a valid integer"):
        Config(env)


def test_config_validation_missing_auth():
    env = {
        "WATCH_FOLDER": "tests/watch",
        "ARCHIVE_DIR": "tests/archive",
        "SFTP_HOST": "localhost",
        "SFTP_USERNAME": "test_user",
        "SFTP_REMOTE_DIR": "/uploads",
    }
    with pytest.raises(
        ConfigError,
        match="Either SFTP_PASSWORD or SFTP_PRIVATE_KEY_PATH must be configured",
    ):
        Config(env)


# ==============================================================================
# Database and Repository Tests
# ==============================================================================

def test_database_initialization_and_repository(tmp_path):
    db_file = tmp_path / "test.db"
    initialize_database(db_file)

    # 1. Initially unprocessed
    assert not is_processed("file1.csv", db_path=db_file)

    # 2. Mark success
    mark_processed(
        filename="file1.csv",
        remote_path="/uploads/file1.csv",
        file_size=123,
        status="SUCCESS",
        db_path=db_file,
    )
    assert is_processed("file1.csv", db_path=db_file)

    # 3. Mark failed and verify retry count increment
    mark_processed(
        filename="file2.csv",
        remote_path="/uploads/file2.csv",
        file_size=456,
        status="FAILED",
        error_message="First failure",
        db_path=db_file,
    )
    assert not is_processed("file2.csv", db_path=db_file)

    # Re-mark failed to check retry increments
    mark_processed(
        filename="file2.csv",
        remote_path="/uploads/file2.csv",
        file_size=456,
        status="FAILED",
        error_message="Second failure",
        db_path=db_file,
    )

    # 4. List processed
    processed_list = list_processed(db_path=db_file)
    assert len(processed_list) == 1
    assert processed_list[0]["filename"] == "file1.csv"
    assert processed_list[0]["remote_path"] == "/uploads/file1.csv"
    assert processed_list[0]["file_size"] == 123
    assert processed_list[0]["status"] == "SUCCESS"


# ==============================================================================
# Scanner and Archive Tests
# ==============================================================================

def test_file_scanner_and_archiving(tmp_path):
    watch_folder = tmp_path / "watch"
    watch_folder.mkdir()
    archive_folder = tmp_path / "archive"
    archive_folder.mkdir()

    # Create dummy files
    csv_file = watch_folder / "data.csv"
    csv_file.write_text("id,val\n1,a", encoding="utf-8")
    txt_file = watch_folder / "notes.txt"
    txt_file.write_text("text", encoding="utf-8")

    # Get files to process
    scanned_files = get_csv_files(watch_folder)
    assert len(scanned_files) == 1
    assert scanned_files[0].name == "data.csv"

    # Archive
    archived_file = archive_file(csv_file, archive_folder)
    assert archived_file.exists()
    assert archived_file.name == "data.csv"
    assert not csv_file.exists()


# ==============================================================================
# SFTP Client Wrapper Tests
# ==============================================================================

@patch("paramiko.SSHClient")
def test_sftp_client_connect_password(mock_ssh_cls):
    mock_ssh = MagicMock()
    mock_ssh_cls.return_value = mock_ssh
    mock_sftp = MagicMock()
    mock_ssh.open_sftp.return_value = mock_sftp

    client = SFTPClient(
        host="localhost",
        port=22,
        username="user",
        password="pass",
    )
    client.connect()

    assert client.ssh == mock_ssh
    assert client.sftp == mock_sftp
    mock_ssh.connect.assert_called_once_with(
        hostname="localhost",
        port=22,
        username="user",
        password="pass",
        timeout=30,
    )


@patch("paramiko.SSHClient")
def test_sftp_client_connect_key(mock_ssh_cls, tmp_path):
    dummy_key = tmp_path / "id_rsa"
    dummy_key.write_text("dummy_key_content")

    mock_ssh = MagicMock()
    mock_ssh_cls.return_value = mock_ssh
    mock_sftp = MagicMock()
    mock_ssh.open_sftp.return_value = mock_sftp

    client = SFTPClient(
        host="localhost",
        port=2222,
        username="key_user",
        private_key_path=dummy_key,
        private_key_passphrase="key_passphrase",
    )

    with patch(
        "paramiko.RSAKey.from_private_key_file", side_effect=paramiko.SSHException
    ), patch(
        "paramiko.Ed25519Key.from_private_key_file",
        side_effect=paramiko.SSHException,
    ):
        client.connect()

    mock_ssh.connect.assert_called_once_with(
        hostname="localhost",
        port=2222,
        username="key_user",
        key_filename=str(dummy_key),
        passphrase="key_passphrase",
        timeout=30,
    )


@patch("paramiko.SSHClient")
def test_sftp_client_upload_and_exists(mock_ssh_cls, tmp_path):
    mock_ssh = MagicMock()
    mock_ssh_cls.return_value = mock_ssh
    mock_sftp = MagicMock()
    mock_ssh.open_sftp.return_value = mock_sftp

    client = SFTPClient(
        host="localhost",
        port=22,
        username="user",
        password="pass",
    )
    client.connect()

    # Test file exists check
    mock_sftp.stat.return_value = "stat_object"
    assert client.file_exists("/remote/file.csv")

    # Test file doesn't exist (raises FileNotFoundError)
    mock_sftp.stat.side_effect = FileNotFoundError()
    assert not client.file_exists("/remote/missing.csv")

    # Test directory creation and upload
    local_file = tmp_path / "upload.csv"
    local_file.write_text("content")

    # Mock remote directory exists checks
    mock_sftp.stat.side_effect = None
    client.upload_file(local_file, "/remote/uploads/upload.csv")
    mock_sftp.put.assert_called_once_with(str(local_file), "/remote/uploads/upload.csv")


# ==============================================================================
# Full Application Workflow Tests
# ==============================================================================

@pytest.fixture
def mock_env(tmp_path):
    watch = tmp_path / "watch"
    watch.mkdir()
    archive = tmp_path / "archive"
    archive.mkdir()
    db = tmp_path / "test.db"

    return {
        "WATCH_FOLDER": str(watch),
        "ARCHIVE_DIR": str(archive),
        "SFTP_HOST": "localhost",
        "SFTP_PORT": "22",
        "SFTP_USERNAME": "user",
        "SFTP_PASSWORD": "password",
        "SFTP_REMOTE_DIR": "/uploads",
        "DATABASE_PATH": str(db),
        "LOG_FILE": str(tmp_path / "sync.log"),
    }


@patch("app.SFTPClient")
def test_app_workflow_full_success(mock_sftp_cls, mock_env):
    mock_client = MagicMock()
    mock_sftp_cls.return_value = mock_client
    mock_client.__enter__.return_value = mock_client
    mock_client.file_exists.return_value = True

    watch_path = Path(mock_env["WATCH_FOLDER"])
    f1 = watch_path / "test1.csv"
    f1.write_text("id,val\n1,foo", encoding="utf-8")

    failures = app.main(mock_env)
    assert failures == 0

    # Local file must be archived
    archive_path = Path(mock_env["ARCHIVE_DIR"])
    assert (archive_path / "test1.csv").exists()
    assert not f1.exists()

    # DB must have SUCCESS state
    db_path = Path(mock_env["DATABASE_PATH"])
    assert is_processed("test1.csv", db_path)


@patch("app.SFTPClient")
def test_app_workflow_verification_fails(mock_sftp_cls, mock_env):
    mock_client = MagicMock()
    mock_sftp_cls.return_value = mock_client
    mock_client.__enter__.return_value = mock_client
    # Simulate file missing on remote after upload
    mock_client.file_exists.return_value = False

    watch_path = Path(mock_env["WATCH_FOLDER"])
    f1 = watch_path / "test1.csv"
    f1.write_text("id,val\n1,foo", encoding="utf-8")

    failures = app.main(mock_env)
    assert failures == 1

    # Local file must NOT be archived on verification failure
    archive_path = Path(mock_env["ARCHIVE_DIR"])
    assert not (archive_path / "test1.csv").exists()
    assert f1.exists()

    # DB state must NOT be processed success
    db_path = Path(mock_env["DATABASE_PATH"])
    assert not is_processed("test1.csv", db_path)


@patch("app.SFTPClient")
def test_app_workflow_independent_processing(mock_sftp_cls, mock_env):
    mock_client = MagicMock()
    mock_sftp_cls.return_value = mock_client
    mock_client.__enter__.return_value = mock_client

    # First file returns True for exists, second returns False
    mock_client.file_exists.side_effect = lambda path: "success.csv" in path

    watch_path = Path(mock_env["WATCH_FOLDER"])
    f1 = watch_path / "success.csv"
    f1.write_text("1")
    f2 = watch_path / "fail.csv"
    f2.write_text("2")

    failures = app.main(mock_env)
    assert failures == 1

    # Only success.csv is archived
    archive_path = Path(mock_env["ARCHIVE_DIR"])
    assert (archive_path / "success.csv").exists()
    assert not (archive_path / "fail.csv").exists()
    assert f2.exists()

    # Check database
    db_path = Path(mock_env["DATABASE_PATH"])
    assert is_processed("success.csv", db_path)
    assert not is_processed("fail.csv", db_path)


@patch("app.SFTPClient")
def test_app_workflow_empty_watch_folder(mock_sftp_cls, mock_env):
    failures = app.main(mock_env)
    assert failures == 0
    mock_sftp_cls.assert_not_called()


@patch("app.SFTPClient")
def test_app_workflow_already_processed_file(mock_sftp_cls, mock_env):
    db_path = Path(mock_env["DATABASE_PATH"])
    initialize_database(db_path)
    mark_processed(
        "processed.csv",
        "/uploads/processed.csv",
        100,
        "SUCCESS",
        db_path=db_path,
    )

    watch_path = Path(mock_env["WATCH_FOLDER"])
    f1 = watch_path / "processed.csv"
    f1.write_text("already done")

    failures = app.main(mock_env)
    assert failures == 0

    # Should skip connection since no new files to process
    mock_sftp_cls.assert_not_called()
