

"""HTTP request logging middleware for the CSA application."""

import logging
import time
from contextvars import ContextVar
from uuid import uuid4

from starlette.types import ASGIApp, Message, Receive, Scope, Send


logger = logging.getLogger(__name__)

# Stores the request ID for the current asynchronous request.
request_id_context: ContextVar[str | None] = ContextVar(
    "request_id",
    default=None,
)


def get_request_id() -> str | None:
    """Return the request ID associated with the current request."""
    return request_id_context.get()


class RequestLoggingMiddleware:
    """Log HTTP request metadata without logging request or response bodies."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:

        # Only process HTTP requests.
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Generate an internal request ID.
        request_id = str(uuid4())

        # Make the ID available to the current request context.
        context_token = request_id_context.set(request_id)

        method = scope["method"]
        start_time = time.perf_counter()

        status_code = 500
        response_started = False

        def get_route_template() -> str:
            """
            Return the complete external route template.

            Combine the mounted router prefix with the
            router-relative route template.

            Never return the raw request path.
            """

            route = scope.get("route")

            if route is None:
                return "unmatched"

            # Get the route template defined inside the router.
            route_path = (
                getattr(route, "path_format", None)
                or getattr(route, "path", None)
            )

            if not route_path:
                return "unmatched"

            # The complete request path includes the router prefix.
            # It is used internally only and is never logged.
            request_path = scope.get("path", "")

            route_segments = [
                segment
                for segment in route_path.split("/")
                if segment
            ]

            request_segments = [
                segment
                for segment in request_path.split("/")
                if segment
            ]

            # Ensure the request has enough segments to match the route.
            if len(request_segments) < len(route_segments):
                return "unmatched"

            # Identify the mounted prefix by excluding the segments
            # represented by the router-relative route template.
            if route_segments:
                prefix_segments = request_segments[
                    :-len(route_segments)
                ]
            else:
                prefix_segments = request_segments

            prefix = (
                "/" + "/".join(prefix_segments)
                if prefix_segments
                else ""
            )

            # Combine the prefix and route template.
            return prefix + route_path

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code, response_started

            if message["type"] == "http.response.start":
                status_code = message["status"]
                response_started = True

                # Attach the generated ID to the HTTP response.
                headers = list(message.get("headers", []))
                headers.append(
                    (b"x-request-id", request_id.encode("ascii"))
                )
                message["headers"] = headers

            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)

        except Exception:
            logger.error(
                "Unhandled exception while processing HTTP request",
                extra={
                    "event": "http_request_failed",
                    "request_id": request_id,
                    "method": method,
                    "route": get_route_template(),
                    "status_code": status_code if response_started else 500,
                },
                exc_info=True,
            )

            # Preserve normal framework/server exception handling.
            raise

        finally:
            duration_ms = (time.perf_counter() - start_time) * 1000

            logger.info(
                "HTTP request completed",
                extra={
                    "event": "http_request",
                    "request_id": request_id,
                    "method": method,
                    "route": get_route_template(),
                    "status_code": status_code,
                    "duration_ms": round(duration_ms, 2),
                },
            )

            # Restore the previous context after processing the request.
            request_id_context.reset(context_token)
