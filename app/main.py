
"""Main FastAPI application module."""

import logging
import secrets
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import APIKeyHeader


from app.config import get_settings
from app.database import get_engine
from app.middleware.request_logging import (
    RequestLoggingMiddleware,
    get_request_id,
)
from app.routers import appointments, patients


# Each module gets its own named logger.
logger = logging.getLogger(__name__)

api_key_header = APIKeyHeader(
    name="X-Api-Key",
    auto_error=False,
)


def validate_api_key(
    x_api_key: str | None = Depends(api_key_header),
    settings=Depends(get_settings),
):
    """Validate the supplied API key without logging the key itself."""

    if not x_api_key:
        logger.warning(
            "API key authentication failed",
            extra={
                "event": "authentication_failed",
                "request_id": get_request_id(),
            },
        )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )

    incoming_key_bytes = x_api_key.encode("utf-8")
    secret_key_bytes = (
        settings.API_KEY.get_secret_value().encode("utf-8")
    )

    # Constant-time comparison helps reduce timing-based information leaks.
    is_valid = secrets.compare_digest(
        incoming_key_bytes,
        secret_key_bytes,
    )

    if not is_valid:
        logger.warning(
            "API key authentication failed",
            extra={
                "event": "authentication_failed",
                "request_id": get_request_id(),
            },
        )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application startup and shutdown."""

    settings = get_settings()
    app.title = settings.APP_NAME

    logger.info(
        "Application startup complete",
        extra={"event": "application_startup"},
    )

    yield

    logger.info(
        "Application shutdown initiated",
        extra={"event": "application_shutdown"},
    )

    await get_engine().dispose()

    logger.info(
        "Application shutdown complete",
        extra={"event": "application_shutdown_complete"},
    )


app = FastAPI(
    lifespan=lifespan,
    title="Loading API...",
)

# Register middleware before mounting the application routers.
app.add_middleware(RequestLoggingMiddleware)


@app.get(
    "/health",
    status_code=status.HTTP_200_OK,
)
async def health_check():
    return {"status": "ok"}


# Mount the patient router with API-key authentication.
app.include_router(
    patients.router,
    dependencies=[Depends(validate_api_key)],
    prefix="/patients",
    tags=["Patients"],
)

# Mount the appointment router with API-key authentication.
app.include_router(
    appointments.router,
    dependencies=[Depends(validate_api_key)],
    prefix="/appointments",
    tags=["Appointments"],
)
