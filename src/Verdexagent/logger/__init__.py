"""Application logging.

Daily date-named log files (e.g. 2026-01-14.log) under ./logs with 7-day
retention, plus a console handler.

Compatibility: every module imports logging via
``from src.leaflogic.logger import logging`` and calls ``logging.info(...)``.
So this package configures logging on import and re-exports the configured
stdlib ``logging`` module, keeping all existing call sites working unchanged.
"""

import logging
from logging.handlers import TimedRotatingFileHandler
import os
from datetime import datetime


# Create daily log files named like 2026-01-14.log in the logs/ directory.
def _date_filename(log_dir: str) -> str:
    return os.path.join(log_dir, datetime.now().strftime("%Y-%m-%d.log"))


class DateNamedTimedRotatingFileHandler(TimedRotatingFileHandler):
    """TimedRotatingFileHandler that uses the current date as the active filename.

    After rotation, it updates `baseFilename` to a new file named with the current
    date so the live file is always YYYY-MM-DD.log.
    """

    def __init__(self, log_dir: str, when="midnight", backupCount=7, encoding="utf-8"):
        self.log_dir = log_dir
        filename = _date_filename(log_dir)
        super().__init__(filename, when=when, backupCount=backupCount, encoding=encoding)

    def doRollover(self):
        # Perform the standard rollover (this renames the current file)
        try:
            super().doRollover()
        except Exception:
            # If something goes wrong, attempt to continue and recreate stream
            pass

        # Update baseFilename and stream to today's date-named file
        new_base = _date_filename(self.log_dir)
        if getattr(self, "baseFilename", None) != new_base:
            self.baseFilename = new_base
            if getattr(self, "stream", None):
                try:
                    self.stream.close()
                except Exception:
                    pass
            # Reopen stream for appending
            self.stream = open(self.baseFilename, "a", encoding=self.encoding)


def setup_logging():
    """Configure root logging with a daily date-named log file (7-day retention)
    and a console handler. Idempotent on repeated calls.
    """
    logger = logging.getLogger()
    if getattr(logger, "_leaflogic_logging_configured", False):
        return

    # Use current working directory (main app dir)
    base_dir = os.getcwd()
    log_dir = os.path.join(base_dir, "logs")
    os.makedirs(log_dir, exist_ok=True)

    fmt = "%(asctime)s %(levelname)s [%(name)s] %(message)s"
    formatter = logging.Formatter(fmt)

    file_handler = DateNamedTimedRotatingFileHandler(
        log_dir=log_dir,
        when="midnight",
        backupCount=7,
        encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG)
    console_handler.setFormatter(formatter)

    # Reset existing handlers to avoid duplicates
    logger.handlers = []
    logger.setLevel(logging.DEBUG)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    logger._leaflogic_logging_configured = True


# Configure on import so `from src.leaflogic.logger import logging` is ready to use.
setup_logging()

__all__ = ["setup_logging", "logging"]
