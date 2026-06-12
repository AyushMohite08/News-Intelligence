import json
from functools import lru_cache
from typing import Any

import redis
from redis.exceptions import RedisError

from core.config import get_settings
from core.logging import get_logger

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def get_redis_client() -> redis.Redis:
    settings = get_settings()
    return redis.from_url(settings.redis_url, decode_responses=True)


def read_json(key: str, default: Any = None) -> Any:
    try:
        raw = get_redis_client().get(key)
    except RedisError as exc:
        logger.warning("Redis read failed for %s: %s", key, exc)
        return default

    if not raw:
        return default

    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        logger.warning("Redis payload decode failed for %s: %s", key, exc)
        return default


def write_json(key: str, payload: Any, ttl_seconds: int) -> bool:
    try:
        get_redis_client().setex(key, ttl_seconds, json.dumps(payload))
        return True
    except RedisError as exc:
        logger.warning("Redis write failed for %s: %s", key, exc)
        return False
