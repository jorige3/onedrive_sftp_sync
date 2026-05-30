from pathlib import Path

def get_csv_files(folder):

    folder = Path(folder)

    return list(
        folder.glob("*.csv")
    )