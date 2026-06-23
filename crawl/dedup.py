import hashlib
import os

import redis
from dotenv import load_dotenv

from logger_config import get_logger

load_dotenv()
logger = get_logger(__name__)
r = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))

SEEN_KEY = "crawl:seen_urls"
TTL_SECONDS = 60 * 60 * 24 * 3


def _hash(url: str) -> str:
    return hashlib.sha256(url.encode()).hexdigest()


def is_seen(url: str) -> bool:
    return bool(r.sismember(SEEN_KEY, _hash(url)))


def mark_seen(url: str) -> None:
    r.sadd(SEEN_KEY, _hash(url))
    r.expire(SEEN_KEY, TTL_SECONDS)


def filter_unseen(urls: list[str]) -> list[str]:
    unseen = [u for u in urls if not is_seen(u)]
    logger.info(f"URL dedup: {len(urls)} total -> {len(unseen)} unseen")
    return unseen
