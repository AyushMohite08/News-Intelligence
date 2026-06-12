import time

from core.cache import read_json, write_json
from core.config import get_settings
from core.logging import get_logger
from summariser.clusterer import cluster_articles
from summariser.llm import summarise_cluster

logger = get_logger(__name__)
settings = get_settings()

API_CALL_DELAY = 0.5


def run_summariser_pipeline() -> list[dict]:
    logger.info("=== Tier 3 summariser pipeline start ===")

    articles = read_json("crawl:articles", default=[])
    if not articles:
        logger.warning("No crawled articles in Redis - run Tier 2 first")
        return []
    logger.info("Loaded %s articles from Redis", len(articles))

    topic_seeds = read_json("discovery:topic_seeds", default=[]) or []
    clusters = cluster_articles(articles, topic_seeds)
    logger.info("Processing %s clusters", len(clusters))

    summaries = []
    for index, cluster in enumerate(clusters, 1):
        logger.info("[%s/%s] Calling API for: %s", index, len(clusters), cluster.topic_entity)

        summary_data = summarise_cluster(
            cluster_entity=cluster.topic_entity,
            combined_text=cluster.combined_text,
            domains=cluster.domains,
        )

        full_summary = {
            "headline": summary_data.get("headline", ""),
            "summary": summary_data.get("summary", ""),
            "bullets": summary_data.get("bullets", []),
            "category": summary_data.get("category", "World"),
            "regions": summary_data.get("regions", []),
            "sentiment": summary_data.get("sentiment", "neutral"),
            "contradiction_flag": summary_data.get("contradiction_flag", False),
            "contradiction_note": summary_data.get("contradiction_note", ""),
            "cluster_id": cluster.cluster_id,
            "topic_entity": cluster.topic_entity,
            "image_url": cluster.image_url,
            "domain_count": len(cluster.domains),
            "domains": cluster.domains,
            "sources": [
                {
                    "domain": article.get("domain", ""),
                    "url": article.get("url", ""),
                    "title": article.get("title", ""),
                }
                for article in cluster.articles
            ],
            "published": next(
                (article.get("published") for article in cluster.articles if article.get("published")),
                "",
            ),
        }
        summaries.append(full_summary)

        if index < len(clusters):
            time.sleep(API_CALL_DELAY)

    write_json("summariser:stories", summaries, settings.summary_ttl_seconds)
    logger.info("Stored %s stories -> summariser:stories (TTL 6h)", len(summaries))

    return summaries


if __name__ == "__main__":
    stories = run_summariser_pipeline()

    print(f"\n{'=' * 65}")
    print(f"  TIER 3 RESULTS - {len(stories)} story summaries")
    print(f"{'=' * 65}")

    for story in stories:
        flag = " [CONTRADICTION]" if story.get("contradiction_flag") else ""
        print(f"\n{'-' * 65}")
        print(f"  {story['headline']}{flag}")
        print(f"  [{story['category']}] {', '.join(story['regions'][:3])}")
        print(f"  {story['summary'][:120]}")
        print(f"  * {story['bullets'][0] if story['bullets'] else ''}")
        print(f"  Sources: {', '.join(story['domains'][:4])}")
        print(f"  image: {'yes' if story['image_url'] else 'no'}")
