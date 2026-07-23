from pathlib import Path


def build_remote_path(
    remote_dir: str,
    filename: str,
) -> str:
    """
    Build the destination path on the SFTP server.
    """

    return f"{remote_dir.rstrip('/')}/{filename}"


def get_filename(file_path) -> str:
    """
    Extract filename from a path.
    """

    return Path(file_path).name