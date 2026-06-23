import os
from dataclasses import dataclass

import requests
from dotenv import load_dotenv

from logger_config import get_logger
from discovery.seriousness import is_serious

load_dotenv()
logger = get_logger(__name__)

NEWSAPI_URL = "https://newsapi.org/v2/top-headlines"
CATEGORIES = ["general", "business", "technology", "science", "health"]


@dataclass
class NewsAPIArticle:
    title: str
    url: str
    source: str
    category: str


def fetch_newsapi_headlines() -> list[NewsAPIArticle]:
    """
    Fetch top English headlines across NewsAPI categories.
    """
    key = os.getenv("NEWSAPI_KEY")
    if not key or key.startswith("your_"):
        logger.warning("NEWSAPI_KEY not set; skipping NewsAPI")
        return []

    articles = []
    for category in CATEGORIES:
        try:
            response = requests.get(
                NEWSAPI_URL,
                params={
                    "apiKey": key,
                    "category": category,
                    "language": "en",
                    "pageSize": 20,
                },
                timeout=10,
            )
            response.raise_for_status()
            data = response.json()
        except Exception as exc:
            logger.warning(f"NewsAPI error for category '{category}': {exc}")
            continue

        for article in data.get("articles", []):
            title = (article.get("title") or "").strip()
            url = article.get("url") or ""
            source = article.get("source", {}).get("name", "")

            if not title or title == "[Removed]" or not url:
                continue
            if not is_serious(title):
                continue

            articles.append(NewsAPIArticle(
                title=title,
                url=url,
                source=source,
                category=category,
            ))

    logger.info(f"NewsAPI: {len(articles)} serious headlines")
    return articles
