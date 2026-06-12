import requests
import os
from dataclasses import dataclass
from dotenv import load_dotenv

from logger_config import get_logger
from discovery.seriousness import is_serious

load_dotenv()
logger = get_logger(__name__)

MEDIASTACK_URL = "https://api.mediastack.com/v1/news"


@dataclass
class GDELTStory:
    title: str
    url: str
    domain: str
    source_count: int


def fetch_gdelt_top_stories(max_records: int = 50) -> list[GDELTStory]:
    """
    Fetch latest headlines via Mediastack free API.
    """
    key = os.getenv("MEDIASTACK_KEY")
    if not key or key.startswith("your_"):
        logger.warning("MEDIASTACK_KEY not set; skipping this source")
        return []

    try:
        raw_limit = min(max(max_records * 2, max_records), 100)
        response = requests.get(
            MEDIASTACK_URL,
            params={
                "access_key": key,
                "languages": "en",
                "sort": "published_desc",
                "limit": raw_limit,
            },
            timeout=15,
        )
        response.raise_for_status()
        data = response.json()
    except Exception as exc:
        logger.warning(f"Mediastack fetch failed: {exc}")
        return []

    stories = []
    for article in data.get("data", []):
        title = (article.get("title") or "").strip()
        url = article.get("url") or ""
        domain = article.get("source") or ""

        if not title or not url:
            continue
        if not is_serious(title):
            continue

        stories.append(GDELTStory(
            title=title,
            url=url,
            domain=domain,
            source_count=1,
        ))

    stories = stories[:max_records]
    logger.info(f"Mediastack: {len(stories)} serious stories")
    return stories


def fetch_gdelt_entity_volume(entity: str) -> int:
    """
    Compatibility stub.
    """
    _ = entity
    return 0
