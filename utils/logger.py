import logging
from pathlib import Path

logger = logging.getLogger("sync")


def setup_logger(log_file: str | Path | None = None, level: int = logging.INFO) -> None:
    """
    Configure the sync logger with standard formatters and handlers.
    Clears existing handlers to avoid duplicates.
    """
    logger.handlers.clear()
    logger.setLevel(level)

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler if log_file is specified
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(str(log_path))
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)