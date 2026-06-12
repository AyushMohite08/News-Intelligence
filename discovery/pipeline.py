from dataclasses import asdict

from core.cache import write_json
from core.config import get_settings
from core.logging import get_logger
from discovery.gdelt import fetch_gdelt_top_stories
from discovery.hackernews import fetch_hn_stories
from discovery.ner import extract_entities
from discovery.newsapi import fetch_newsapi_headlines
from discovery.scorer import score_topics
from discovery.sitemap import fetch_all_sitemaps

logger = get_logger(__name__)
settings = get_settings()


def run_discovery_pipeline() -> list[dict]:
    logger.info("=== Discovery pipeline start ===")

    sitemap_articles = fetch_all_sitemaps(max_age_hours=6)
    hn_stories = fetch_hn_stories(limit=30)
    gdelt_stories = fetch_gdelt_top_stories(max_records=50)
    newsapi_articles = fetch_newsapi_headlines()

    logger.info(
        "Raw: %s sitemap | %s HN | %s GDELT | %s NewsAPI",
        len(sitemap_articles),
        len(hn_stories),
        len(gdelt_stories),
        len(newsapi_articles),
    )
    logger.info(
        "Seriousness filtering: applied within each source fetcher (sitemap/HN/GDELT/NewsAPI)"
    )

    all_titles = (
        [article.title for article in sitemap_articles]
        + [story.title for story in hn_stories]
        + [story.title for story in gdelt_stories]
        + [article.title for article in newsapi_articles]
    )
    ner_entities = extract_entities(all_titles)
    logger.info("NER entities: %s | top 5: %s", len(ner_entities), ner_entities.most_common(5))

    seeds = score_topics(
        sitemap_articles=sitemap_articles,
        hn_stories=hn_stories,
        gdelt_stories=gdelt_stories,
        newsapi_articles=newsapi_articles,
        ner_entities=ner_entities,
    )

    payload = [asdict(seed) for seed in seeds]
    if write_json("discovery:topic_seeds", payload, settings.discovery_ttl_seconds):
        logger.info("Stored %s seeds in Redis", len(payload))

    return payload


if __name__ == "__main__":
    seeds = run_discovery_pipeline()

    print("\n" + "=" * 62)
    print("  TOP TOPICS RIGHT NOW")
    print("=" * 62)
    for index, seed in enumerate(seeds[:15], 1):
        bar = "#" * int(seed["score"] * 20)
        print(f"\n{index:2}. {seed['entity']}")
        print(f"    {bar} {seed['score']:.3f}")
        print(
            f"    domains={seed['domain_count']}  hn={seed['hn_score']:.2f}  "
            f"gdelt={seed['gdelt_score']:.2f}  newsapi={seed['newsapi_score']:.2f}"
        )
        if seed["titles"]:
            print(f"    -> {seed['titles'][0][:75]}")
