import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from .config import settings


def configure_logging() -> None:
    Path("logs").mkdir(exist_ok=True)
    root = logging.getLogger("career_matcher")
    if root.handlers:
        return
    root.setLevel(settings.log_level)
    handler = RotatingFileHandler("logs/career_matcher.log", maxBytes=2_000_000, backupCount=3)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    root.addHandler(handler)

