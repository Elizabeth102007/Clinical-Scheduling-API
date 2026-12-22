
"""Process entry point for the Clinical Scheduling API."""

import os

from app.config import get_settings
from app.logging_config import setup_logging


def main() -> None:
    """Load settings, configure logging and start the ASGI server."""

    settings = get_settings()

    setup_logging(
        level=settings.LOG_LEVEL,
        log_format=settings.LOG_FORMAT,
    )

    # Import Uvicorn after configuring logging.
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8080")),
        log_config=None,
        access_log=False,
    )


if __name__ == "__main__":
    main()
