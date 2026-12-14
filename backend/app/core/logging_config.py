"""Application-wide structured logging and request-scoped metrics."""

import json
import logging
import os
import sys
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")
db_query_count_var: ContextVar[int] = ContextVar("db_query_count", default=0)
db_time_ms_var: ContextVar[float] = ContextVar("db_time_ms", default=0.0)


class JsonFormatter(logging.Formatter):
    """Emit one JSON object per log record for container log collectors."""

    _EXTRA_FIELDS = (
        "http_method",
        "http_path",
        "status_code",
        "duration_ms",
        "db_query_count",
        "db_time_ms",
        "user_id",
        "job_id",
        "queue_name",
        "slow_query_ms",
    )

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(
                record.created, tz=timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", request_id_var.get()),
            "process_id": record.process,
        }

        for field in self._EXTRA_FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str, separators=(",", ":"))


def setup_logging() -> None:
    """Configure stdout JSON logging; suitable for Docker and cloud platforms."""
    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(level)

    # The request middleware below provides one access log with request metrics.
    logging.getLogger("uvicorn.access").disabled = True
