import hashlib

from redis.exceptions import RedisError

from core.cache import get_redis_client
from core.logging import get_logger

logger = get_logger(__name__)

SEEN_KEY = "crawl:seen_urls"
TTL_SECONDS = 60 * 60 * 24 * 3


def _hash(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()


def is_seen(url: str) -> bool:
    try:
        return bool(get_redis_client().sismember(SEEN_KEY, _hash(url)))
    except RedisError as exc:
        logger.warning("Redis unavailable during seen check: %s", exc)
        return False


def mark_seen(url: str) -> None:
    try:
        client = get_redis_client()
        client.sadd(SEEN_KEY, _hash(url))
        client.expire(SEEN_KEY, TTL_SECONDS)
    except RedisError as exc:
        logger.warning("Redis unavailable while marking seen URL: %s", exc)


def filter_unseen(urls: list[str]) -> list[str]:
    unseen = [url for url in urls if not is_seen(url)]
    logger.info("URL dedup: %s total -> %s unseen", len(urls), len(unseen))
    return unseen
