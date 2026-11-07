"""Registro único del kit: consola + work/kit_log.txt (INFO, OK, WARN, ERROR)."""
import logging
import sys
from pathlib import Path

OK_LEVEL = 25  # entre INFO y WARNING: "cosas conseguidas"
logging.addLevelName(OK_LEVEL, "OK")

_NAME = "kit"
_FORMAT = "%(asctime)s [%(levelname)-5s] %(message)s"


class KitLogger(logging.Logger):
    def ok(self, message: str, *args) -> None:
        self.log(OK_LEVEL, message, *args)


logging.setLoggerClass(KitLogger)


def setup(work_dir: Path, console: bool = True) -> KitLogger:
    logger = logging.getLogger(_NAME)
    if logger.handlers:
        return logger
    logger.setLevel(logging.DEBUG)
    work_dir.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(work_dir / "kit_log.txt", encoding="utf-8")
    file_handler.setFormatter(logging.Formatter(_FORMAT, "%H:%M:%S"))
    logger.addHandler(file_handler)
    if console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(logging.Formatter("[%(levelname)-5s] %(message)s"))
        logger.addHandler(console_handler)
    return logger


def get() -> KitLogger:
    return logging.getLogger(_NAME)  # type: ignore[return-value]
