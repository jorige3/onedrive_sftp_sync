from pathlib import Path

import paramiko

from utils.logger import logger


class SFTPError(Exception):
    """Base exception class for all SFTP related errors."""
    pass

class SFTPConnectionError(SFTPError):
    """Exception raised when connection to the SFTP server fails."""
    pass

class SFTPUploadError(SFTPError):
    """Exception raised when a file upload operation fails."""
    pass


class SFTPClient:
    """A context-manager ready Paramiko SSH/SFTP client wrapper."""

    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str | None = None,
        private_key_path: Path | None = None,
        private_key_passphrase: str | None = None,
    ) -> None:
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.private_key_path = Path(private_key_path) if private_key_path else None
        self.private_key_passphrase = private_key_passphrase

        self.ssh: paramiko.SSHClient | None = None
        self.sftp: paramiko.SFTPClient | None = None

    def connect(self) -> None:
        """Establish connection to SFTP server."""
        try:
            self.ssh = paramiko.SSHClient()

            # Load system SSH host keys.
            # Do NOT disable host-key checking silently.
            self.ssh.load_system_host_keys()
            self.ssh.set_missing_host_key_policy(paramiko.RejectPolicy())

            connect_kwargs = {
                "hostname": self.host,
                "port": self.port,
                "username": self.username,
                "timeout": 30,
            }

            if self.private_key_path:
                # Attempt to load the private key
                try:
                    key = paramiko.RSAKey.from_private_key_file(
                        str(self.private_key_path),
                        password=self.private_key_passphrase,
                    )
                except paramiko.SSHException:
                    try:
                        key = paramiko.Ed25519Key.from_private_key_file(
                            str(self.private_key_path),
                            password=self.private_key_passphrase,
                        )
                    except paramiko.SSHException:
                        # Fallback: let paramiko detect it by passing key_filename
                        key = None

                if key:
                    connect_kwargs["pkey"] = key
                else:
                    connect_kwargs["key_filename"] = str(self.private_key_path)
                    if self.private_key_passphrase:
                        connect_kwargs["passphrase"] = self.private_key_passphrase
            else:
                connect_kwargs["password"] = self.password

            self.ssh.connect(**connect_kwargs)
            self.sftp = self.ssh.open_sftp()
            logger.info("SFTP connection established successfully")

        except Exception as e:
            self.disconnect()
            raise SFTPConnectionError(
                f"Failed to connect to SFTP server: {e}"
            ) from e

    def disconnect(self) -> None:
        """Cleanly close SFTP and SSH connections."""
        if self.sftp:
            try:
                self.sftp.close()
            except Exception:
                pass
            self.sftp = None

        if self.ssh:
            try:
                self.ssh.close()
            except Exception:
                pass
            self.ssh = None
        logger.info("SFTP connection closed cleanly")

    def upload_file(self, local_path: Path, remote_path: str) -> None:
        """Upload a local file to the remote path."""
        if not self.sftp:
            raise SFTPConnectionError("SFTP client is not connected")

        local_path = Path(local_path)
        if not local_path.exists():
            raise SFTPUploadError(f"Local file does not exist: {local_path}")

        try:
            # Ensure the parent remote directory exists
            remote_dir = str(Path(remote_path).parent)
            self._ensure_remote_dir(remote_dir)

            self.sftp.put(str(local_path), remote_path)
            logger.info(f"Uploaded file to remote: {remote_path}")
        except Exception as e:
            raise SFTPUploadError(
                f"Failed to upload {local_path} to {remote_path}: {e}"
            ) from e

    def file_exists(self, remote_path: str) -> bool:
        """Check if a remote file exists at the given path."""
        if not self.sftp:
            raise SFTPConnectionError("SFTP client is not connected")
        try:
            self.sftp.stat(remote_path)
            return True
        except FileNotFoundError:
            return False
        except Exception as e:
            raise SFTPError(
                f"Error checking remote file existence for {remote_path}: {e}"
            ) from e

    def _ensure_remote_dir(self, remote_dir: str) -> None:
        """Recursively ensure that a remote directory exists."""
        if not self.sftp:
            raise SFTPConnectionError("SFTP client is not connected")

        if remote_dir in (".", "", "/"):
            return

        parts = remote_dir.strip("/").split("/")
        path_acc = "/" if remote_dir.startswith("/") else ""

        for part in parts:
            if not part:
                continue
            path_acc = f"{path_acc.rstrip('/')}/{part}"
            try:
                self.sftp.stat(path_acc)
            except FileNotFoundError:
                try:
                    self.sftp.mkdir(path_acc)
                    logger.info(f"Created remote directory: {path_acc}")
                except Exception as e:
                    # Verify if it was created by another process or if it exists now
                    try:
                        self.sftp.stat(path_acc)
                    except FileNotFoundError:
                        raise SFTPUploadError(
                            f"Failed to create remote directory {path_acc}: {e}"
                        ) from e

    def __enter__(self) -> "SFTPClient":
        self.connect()
        return self

    def __exit__(self, exc_type: any, exc_val: any, exc_tb: any) -> None:
        self.disconnect()