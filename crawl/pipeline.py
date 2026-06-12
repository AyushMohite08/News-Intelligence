import time

from core.cache import read_json, write_json
from core.config import get_settings
from core.logging import get_logger

from crawl.dedup import filter_unseen, mark_seen
from crawl.extractor import extract
from crawl.fetcher import smart_fetch
from crawl.minhash_dedup import is_duplicate

logger = get_logger(__name__)
settings = get_settings()

MAX_URLS_PER_SEED = 5
MAX_TOTAL_ARTICLES = 150
POLITENESS_DELAY = 1.5
CRAWL_SKIP_DOMAINS = {
    "reuters.com",
    "ft.com",
    "wsj.com",
    "bloomberg.com",
    "nytimes.com",
}


def run_crawl_pipeline() -> list[dict]:
    logger.info("=== Tier 2 crawl pipeline start ===")

    seeds = read_json("discovery:topic_seeds", default=[])
    if not seeds:
        logger.warning("No topic seeds in Redis - run Tier 1 first")
        return []

    logger.info("Loaded %s seeds from Redis", len(seeds))

    all_urls: list[str] = []
    for seed in seeds:
        all_urls.extend(seed.get("urls", [])[:MAX_URLS_PER_SEED])

    fresh_urls = filter_unseen(all_urls)
    articles = []
    domain_hits: dict[str, float] = {}

    for url in fresh_urls[:MAX_TOTAL_ARTICLES]:
        domain = url.split("/")[2].replace("www.", "") if "//" in url else ""
        if any(skip in domain for skip in CRAWL_SKIP_DOMAINS):
            logger.debug("Skipping paywalled domain: %s", domain)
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
            logger.debug("Too thin (%sw), skipping: %s", article.word_count, url[:60])
            continue

        if is_duplicate(article.body, url):
            logger.debug("Duplicate: %s", url[:70])
            continue

        articles.append(article)
        logger.info(
            "[%-9s] %4sw  %-25s  %s",
            fetch_result.method,
            article.word_count,
            article.domain,
            article.title[:45],
        )

    logger.info("Crawl done: %s unique articles", len(articles))

    payload = [
        {
            "url": article.url,
            "title": article.title,
            "body": article.body,
            "image_url": article.image_url,
            "author": article.author,
            "published": article.published,
            "word_count": article.word_count,
            "domain": article.domain,
        }
        for article in articles
    ]
    write_json("crawl:articles", payload, settings.article_ttl_seconds)
    logger.info("Stored %s articles -> crawl:articles (TTL 6h)", len(payload))
    return payload


if __name__ == "__main__":
    results = run_crawl_pipeline()
    print(f"\n{'=' * 62}")
    print(f"  TIER 2 RESULTS - {len(results)} articles extracted")
    print(f"{'=' * 62}")
    for article in results[:10]:
        print(f"\n  {article['title'][:65]}")
