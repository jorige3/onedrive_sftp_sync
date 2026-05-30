from pathlib import Path


def get_csv_files(folder):
    """
    Return all CSV files in a folder.
    """

    folder = Path(folder)

    return list(folder.glob("*.csv"))