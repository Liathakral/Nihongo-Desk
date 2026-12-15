"""Small, fail-open Redis cache for per-user timeline aggregates."""
import json
import logging

from app.core.redis import redis_conn

logger = logging.getLogger(__name__)
TIMELINE_CACHE_TTL_SECONDS = 60


def timeline_cache_key(user_id: int) -> str:
    return f"nihongo:timeline:v1:user:{user_id}"


def get_cached_timeline(user_id: int):
    try:
        value = redis_conn.get(timeline_cache_key(user_id))
        return json.loads(value) if value else None
    except Exception:
        # Redis is an optimization; the database remains the source of truth.
        logger.exception("Timeline cache read failed")
        return None


def cache_timeline(user_id: int, payload: dict) -> None:
    try:
        redis_conn.setex(
            timeline_cache_key(user_id),
            TIMELINE_CACHE_TTL_SECONDS,
            json.dumps(payload),
        )
    except Exception:
        logger.exception("Timeline cache write failed")


def invalidate_timeline_cache(user_id: int) -> None:
    try:
        redis_conn.delete(timeline_cache_key(user_id))
    except Exception:
        logger.exception("Timeline cache invalidation failed")
