import json
from pathlib import Path


TRACKER_FILE = "processed_files.json"


def load_processed_files():
    tracker = Path(TRACKER_FILE)

    if not tracker.exists():
        return []

    if tracker.stat().st_size == 0:
        return []

    try:
        with open(tracker, "r") as f:
            return json.load(f)

    except json.JSONDecodeError:
        return []


def save_processed_files(files):
    with open(TRACKER_FILE, "w") as f:
        json.dump(files, f, indent=4)


def is_processed(filename):
    processed = load_processed_files()
    return filename in processed


def mark_processed(filename):
    processed = load_processed_files()

    if filename not in processed:
        processed.append(filename)

    save_processed_files(processed)