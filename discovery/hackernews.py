# discovery/hackernews.py
import requests
import time
from dataclasses import dataclass
from typing import List
from logger_config import get_logger
from discovery.seriousness import is_serious_hn

logger = get_logger(__name__)

HN_TOP_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
HN_BEST_URL = "https://hacker-news.firebaseio.com/v0/beststories.json"
HN_ITEM_URL = "https://hacker-news.firebaseio.com/v0/item/{}.json"

@dataclass
class HNStory:
    title: str
    url: str
    score: int
    comments: int

def fetch_hn_stories(limit: int = 30) -> List[HNStory]:
    """Fetch top/best stories from Hacker News + apply seriousness filter."""
    logger.info("=== Starting Hacker News signal fetcher ===")
    stories = []
    seen_ids = set()

    for endpoint in [HN_TOP_URL, HN_BEST_URL]:
        try:
            resp = requests.get(endpoint, timeout=8)
            resp.raise_for_status()
            story_ids = resp.json()[:limit]
        except Exception as e:
            logger.warning(f"HN fetch failed for {endpoint}: {e}")
            continue

        for story_id in story_ids:
            if story_id in seen_ids:
                continue
            seen_ids.add(story_id)

            try:
                item_resp = requests.get(HN_ITEM_URL.format(story_id), timeout=5)
                item = item_resp.json()

                title = item.get("title", "").strip()
                url = item.get("url", "")
                if not url or title.startswith(("Ask HN", "Show HN", "Tell HN")):
                    continue

                stories.append(HNStory(
                    title=title,
                    url=url,
                    score=item.get("score", 0),
                    comments=item.get("descendants", 0),
                ))
            except Exception as e:
                logger.warning(f"HN item {story_id} failed: {e}")
                continue

            time.sleep(0.05)  # polite rate limit

    logger.info(f"Raw HN stories: {len(stories)}")

    serious_stories = [s for s in stories if is_serious_hn(s.title)]

    logger.info(f"After seriousness filter: {len(serious_stories)} HN stories kept")
    return serious_stories