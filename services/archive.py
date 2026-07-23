import shutil
from pathlib import Path


def archive_file(file_path, archive_dir):
    archive_dir = Path(archive_dir)
    archive_dir.mkdir(exist_ok=True)

    destination = archive_dir / Path(file_path).name

    shutil.move(file_path, destination)

    return destination