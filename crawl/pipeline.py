import json
import os
import time

import redis
from dotenv import load_dotenv

from logger_config import get_logger

from crawl.dedup import filter_unseen, mark_seen
from crawl.fetcher import smart_fetch
from crawl.extractor import extract
from crawl.minhash_dedup import is_duplicate

load_dotenv()
logger = get_logger(__name__)
r = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))

MAX_URLS_PER_SEED = 15
MAX_TOTAL_ARTICLES = 1500
POLITENESS_DELAY = 1.5
ARTICLE_TTL = 60 * 60 * 6
CRAWL_SKIP_DOMAINS = {
    "reuters.com",
    "ft.com",
    "wsj.com",
    "bloomberg.com",
    "nytimes.com",
}


def run_crawl_pipeline() -> list[dict]:
    logger.info("=== Tier 2 crawl pipeline start ===")

    raw = r.get("discovery:topic_seeds")
    if not raw:
        logger.warning("No topic seeds in Redis - run Tier 1 first")
        return []

    seeds = json.loads(raw)
    logger.info(f"Loaded {len(seeds)} seeds from Redis")

    all_urls: list[str] = []
    for seed in seeds:
        all_urls.extend(seed.get("urls", [])[:MAX_URLS_PER_SEED])

    fresh_urls = filter_unseen(all_urls)

    articles = []
    domain_hits: dict[str, float] = {}

    for url in fresh_urls[:MAX_TOTAL_ARTICLES]:
        domain = url.split("/")[2].replace("www.", "") if "//" in url else ""
        if any(skip in domain for skip in CRAWL_SKIP_DOMAINS):
            logger.debug(f"Skipping paywalled domain: {domain}")
            mark_seen(url)
            continue

        elapsed = time.time() - domain_hits.get(domain, 0)
        if elapsed < POLITENESS_DELAY:
            time.sleep(POLITENESS_DELAY - elapsed)

        fetch_result = smart_fetch(url)
        domain_hits[domain] = time.time()
        mark_seen(url)

        if not fetch_result.success or not fetch_result.html:
            continue

        article = extract(url, fetch_result.html)
        if not article:
            continue

        if article.word_count < 150:
            logger.debug(f"Too thin ({article.word_count}w), skipping: {url[:60]}")
            continue

        if is_duplicate(article.body, url):
            logger.debug(f"Duplicate: {url[:70]}")
            continue

        articles.append(article)
        logger.info(
            f"[{fetch_result.method:9}] {article.word_count:4}w  "
            f"{article.domain:25}  {article.title[:45]}"
        )

    logger.info(f"Crawl done: {len(articles)} unique articles")

    payload = json.dumps([
        {
            "url": a.url,
            "title": a.title,
            "body": a.body,
            "image_url": a.image_url,
            "author": a.author,
            "published": a.published,
            "word_count": a.word_count,
            "domain": a.domain,
        }
        for a in articles
    ])
    r.setex("crawl:articles", ARTICLE_TTL, payload)
    logger.info(f"Stored {len(articles)} articles -> crawl:articles (TTL 6h)")
    return articles


if __name__ == "__main__":
    results = run_crawl_pipeline()
    print(f"\n{'=' * 62}")
    print(f"  TIER 2 RESULTS - {len(results)} articles extracted")
    print(f"{'=' * 62}")
    for a in results[:10]:
        print(f"\n  {a['title'][:65]}" if isinstance(a, dict) else f"\n  {a.title[:65]}")
