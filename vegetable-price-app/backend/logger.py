"""One logger for the whole backend: prints to the terminal and to logs/app.log."""
import logging
from logging.handlers import RotatingFileHandler

from backend.config import LOG_FILE


def get_logger() -> logging.Logger:
    logger = logging.getLogger("vegetable_app")
    if logger.handlers:  # already set up
        return logger

    LOG_FILE.parent.mkdir(exist_ok=True)
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    for handler in (logging.StreamHandler(),
                    RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=3)):
        handler.setFormatter(fmt)
        logger.addHandler(handler)
    return logger


logger = get_logger()
