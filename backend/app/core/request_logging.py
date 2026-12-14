"""ASGI middleware for request IDs, latency and database query metrics."""

import logging
import re
import time
from uuid import uuid4

from app.core.logging_config import (
    db_query_count_var,
    db_time_ms_var,
    request_id_var,
)

logger = logging.getLogger(__name__)
_REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,128}$")


class RequestLoggingMiddleware:
    """Log one structured completion record for each HTTP request."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_headers = dict(scope.get("headers", []))
        supplied_id = request_headers.get(b"x-request-id", b"").decode(
            "ascii", errors="ignore"
        )
        request_id = (
            supplied_id
            if _REQUEST_ID_PATTERN.fullmatch(supplied_id)
            else str(uuid4())
        )

        request_token = request_id_var.set(request_id)
        query_token = db_query_count_var.set(0)
        db_time_token = db_time_ms_var.set(0.0)

        started_at = time.perf_counter()
        status_code = 500
        method = scope.get("method", "UNKNOWN")
        path = scope.get("path", "")
        response_started = False

        async def send_with_request_id(message):
            nonlocal status_code, response_started

            if message["type"] == "http.response.start":
                response_started = True
                status_code = message["status"]
                headers = list(message.get("headers", []))
                headers.append((b"x-request-id", request_id.encode("ascii")))
                message = {**message, "headers": headers}

            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        except Exception:
            logger.exception(
                "http_request_unhandled_exception",
                extra={"http_method": method, "http_path": path},
            )
            raise
        finally:
            duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
            logger.info(
                "http_request_completed",
                extra={
                    "http_method": method,
                    "http_path": path,
                    "status_code": status_code,
                    "duration_ms": duration_ms,
                    "db_query_count": db_query_count_var.get(),
                    "db_time_ms": round(db_time_ms_var.get(), 2),
                },
            )
            request_id_var.reset(request_token)
            db_query_count_var.reset(query_token)
            db_time_ms_var.reset(db_time_token)
