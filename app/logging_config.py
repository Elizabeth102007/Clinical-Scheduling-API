
"""Central logging configuration for the CSA application."""

import json
import logging
import logging.config
import traceback
from datetime import datetime, timezone
from types import TracebackType
from typing import Any


# Only explicitly approved fields can be added to structured log records.
_ALLOWED_EXTRA_FIELDS = {
    "event": str,
    "request_id": str,
    "method": str,
    "route": str,
    "status_code": int,
    "duration_ms": (int, float),
}


def safe_traceback(
    exc_info: tuple[
        type[BaseException],
        BaseException,
        TracebackType | None,
    ],
) -> str:
    """Format exception type and stack locations without exception messages."""

    exc = exc_info[1]
    parts: list[str] = []
    seen: set[int] = set()

    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))

        frames = traceback.extract_tb(exc.__traceback__)

        frame_details = "\n".join(
            f'  File "{frame.filename}", '
            f"line {frame.lineno}, in {frame.name}"
            for frame in frames
        )

        exception_type = (
            f"{type(exc).__module__}.{type(exc).__name__}"
        )

        if frame_details:
            parts.append(f"{frame_details}\n{exception_type}")
        else:
            parts.append(exception_type)

        # Follow the explicit cause first.
        if exc.__cause__ is not None:
            exc = exc.__cause__

        # Otherwise follow implicit exception context if it is not suppressed.
        elif not exc.__suppress_context__:
            exc = exc.__context__

        else:
            exc = None

    return "\nCaused by:\n".join(parts)


class SafeTextFormatter(logging.Formatter):
    """Text formatter that omits exception messages from tracebacks."""

    def formatException(self, exc_info: Any) -> str:
        return safe_traceback(exc_info)


class SafeJsonFormatter(logging.Formatter):
    """JSON formatter with an allowlist for additional log fields."""

    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(
                record.created,
                timezone.utc,
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        for field, expected_type in _ALLOWED_EXTRA_FIELDS.items():
            if not hasattr(record, field):
                continue

            value = getattr(record, field)

            # bool is a subclass of int, but is not a valid status/duration.
            if field in {"status_code", "duration_ms"} and isinstance(
                value, bool
            ):
                continue

            if isinstance(value, expected_type):
                entry[field] = value

        if record.exc_info:
            entry["exception"] = safe_traceback(record.exc_info)

        return json.dumps(entry)


def setup_logging(
    level: str = "INFO",
    log_format: str = "text",
) -> None:
    """Configure application, Uvicorn and SQLAlchemy logging."""

    normalized_level = level.upper()
    normalized_format = log_format.lower()

    if normalized_level not in logging.getLevelNamesMapping():
        raise ValueError(f"Unsupported logging level: {level!r}")

    if normalized_format == "text":
        formatter: dict[str, Any] = {
            "()": SafeTextFormatter,
            "fmt": (
                "%(asctime)s %(levelname)s "
                "[%(name)s] %(message)s"
            ),
            "datefmt": "%Y-%m-%dT%H:%M:%S%z",
        }

    elif normalized_format == "json":
        formatter = {
            "()": SafeJsonFormatter,
        }

    else:
        raise ValueError(
            f"Unsupported logging format: {log_format!r}"
        )

    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,

            "formatters": {
                "standard": formatter,
            },

            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "stream": "ext://sys.stdout",
                    "formatter": "standard",
                },
            },

            "root": {
                "level": normalized_level,
                "handlers": ["console"],
            },

            "loggers": {
                # Uvicorn logs use our root handler and formatter.
                "uvicorn": {
                    "handlers": [],
                    "level": normalized_level,
                    "propagate": True,
                },

                "uvicorn.error": {
                    "handlers": [],
                    "level": normalized_level,
                    "propagate": True,
                },

                # Our request middleware will replace access logging.
                "uvicorn.access": {
                    "handlers": [],
                    "level": "CRITICAL",
                    "propagate": False,
                },

                # Avoid SQL statements and parameter logging.
                "sqlalchemy.engine": {
                    "handlers": [],
                    "level": "WARNING",
                    "propagate": True,
                },

                "sqlalchemy.pool": {
                    "handlers": [],
                    "level": "WARNING",
                    "propagate": True,
                },
            },
        }
    )
