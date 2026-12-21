import json
import logging
import logging.config
import sys
import traceback
from datetime import datetime, timezone

# Attributes every LogRecord has. Anything else was passed through `extra=`.
_STANDARD_ATTRS = set(vars(logging.makeLogRecord({}))) | {
    "message", "asctime", "taskName", "color_message"
}


def safe_traceback(exc_info) -> str:
    """Stack frames and exception types only.

    Exception messages are left out on purpose: database errors can
    contain patient data.
    """
    exc = exc_info[1]
    parts, seen = [], set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        frames = "".join(traceback.format_tb(exc.__traceback__))
        parts.append(f"{frames}{type(exc).__module__}.{type(exc).__name__}")
        exc = exc.__cause__ or (None if exc.__suppress_context__ else exc.__context__)
    return "\nCaused by:\n".join(parts)


class TextFormatter(logging.Formatter):
    def formatException(self, exc_info) -> str:
        return safe_traceback(exc_info)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key, value in vars(record).items():
            if key not in _STANDARD_ATTRS and key not in entry:
                entry[key] = value
        if record.exc_info:
            entry["exception"] = safe_traceback(record.exc_info)
        return json.dumps(entry, default=str)


def setup_logging(level: str = "INFO", log_format: str = "text") -> None:
    if log_format == "json":
        formatter = {"()": JsonFormatter}
    else:
        formatter = {
            "()": TextFormatter,
            "fmt": "%(asctime)s %(levelname)s [%(name)s] %(message)s",
        }

    logging.config.dictConfig({
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {"default": formatter},
        "handlers": {
            "stdout": {
                "class": "logging.StreamHandler",
                "stream": sys.stdout,
                "formatter": "default",
            }
        },
        "root": {"level": level, "handlers": ["stdout"]},
        "loggers": {
            # Remove Uvicorn's own handlers so its logs go through ours
            "uvicorn": {"handlers": [], "level": level, "propagate": True},
            "uvicorn.error": {"handlers": [], "level": level, "propagate": True},
            "uvicorn.access": {"handlers": [], "level": level, "propagate": True},
            # Never let DEBUG print SQL rows or parameters
            "sqlalchemy.engine": {"level": "WARNING"},
        },
    })