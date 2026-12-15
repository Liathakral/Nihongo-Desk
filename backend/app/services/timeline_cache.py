"""Small Redis cache for per-user timeline analytics.

Redis is optional for correctness: cache failures fall back to PostgreSQL.
"""
import json
import logging

from app.core.redis import redis_conn

logger = logging.getLogger(__name__)
TIMELINE_CACHE_TTL_SECONDS = 45


def get_timeline_cache(user_id: int):
    try:
        value = redis_conn.get(f"timeline:analytics:user:{user_id}")
        return json.loads(value) if value else None
    except Exception:
        logger.exception("timeline_cache_read_failed", extra={"user_id": user_id})
        return None


def set_timeline_cache(user_id: int, payload: dict) -> None:
    try:
        redis_conn.setex(
            f"timeline:analytics:user:{user_id}",
            TIMELINE_CACHE_TTL_SECONDS,
            json.dumps(payload),
        )
    except Exception:
        logger.exception("timeline_cache_write_failed", extra={"user_id": user_id})


def invalidate_timeline_cache(user_id: int) -> None:
    try:
        redis_conn.delete(f"timeline:analytics:user:{user_id}")
    except Exception:
        logger.exception("timeline_cache_invalidation_failed", extra={"user_id": user_id})
