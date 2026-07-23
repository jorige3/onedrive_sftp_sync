import os
from pathlib import Path

from dotenv import load_dotenv


class ConfigError(ValueError):
    """Exception raised for errors in the configuration."""
    pass

class Config:
    """Configuration class for validating and holding application settings."""

    def __init__(self, env_dict: dict[str, str] | None = None) -> None:
        """Initialize configuration from env_dict or os.environ."""
        if env_dict is None:
            load_dotenv()
            env_dict = dict(os.environ)

        # WATCH_FOLDER validation
        watch_folder_str = env_dict.get("WATCH_FOLDER")
        if not watch_folder_str:
            raise ConfigError("WATCH_FOLDER must be configured")
        self.WATCH_FOLDER = Path(watch_folder_str)

        # ARCHIVE_DIR validation
        archive_dir_str = env_dict.get("ARCHIVE_DIR")
        if not archive_dir_str:
            raise ConfigError("ARCHIVE_DIR must be configured")
        self.ARCHIVE_DIR = Path(archive_dir_str)

        # SFTP configuration validation
        self.SFTP_HOST = env_dict.get("SFTP_HOST")
        if not self.SFTP_HOST:
            raise ConfigError("SFTP_HOST must be configured")

        port_str = env_dict.get("SFTP_PORT", "22")
        try:
            self.SFTP_PORT = int(port_str)
            if not (1 <= self.SFTP_PORT <= 65535):
                raise ValueError()
        except ValueError:
            raise ConfigError(
                f"SFTP_PORT must be a valid integer between 1 and 65535, "
                f"got: '{port_str}'"
            )

        self.SFTP_USERNAME = env_dict.get("SFTP_USERNAME")
        if not self.SFTP_USERNAME:
            raise ConfigError("SFTP_USERNAME must be configured")

        self.SFTP_PASSWORD = env_dict.get("SFTP_PASSWORD")
        self.SFTP_PRIVATE_KEY_PATH = env_dict.get("SFTP_PRIVATE_KEY_PATH")
        if self.SFTP_PRIVATE_KEY_PATH:
            self.SFTP_PRIVATE_KEY_PATH = Path(self.SFTP_PRIVATE_KEY_PATH)
        self.SFTP_PRIVATE_KEY_PASSPHRASE = env_dict.get("SFTP_PRIVATE_KEY_PASSPHRASE")

        if not self.SFTP_PASSWORD and not self.SFTP_PRIVATE_KEY_PATH:
            raise ConfigError(
                "Either SFTP_PASSWORD or SFTP_PRIVATE_KEY_PATH must be configured"
            )

        # Support both SFTP_REMOTE_DIR and older REMOTE_DIR name
        self.SFTP_REMOTE_DIR = (
            env_dict.get("SFTP_REMOTE_DIR") or env_dict.get("REMOTE_DIR")
        )
        if not self.SFTP_REMOTE_DIR:
            raise ConfigError("SFTP_REMOTE_DIR must be configured")

        # Database path defaults to database/uploads.db
        db_path_str = (
            env_dict.get("DATABASE_PATH")
            or env_dict.get("DATABASE_FILE")
            or "database/uploads.db"
        )
        self.DATABASE_PATH = Path(db_path_str)

        self.LOG_FILE = env_dict.get("LOG_FILE")