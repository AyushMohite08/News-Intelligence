# summariser/pipeline.py
import json
import os
import time
import redis
from dotenv import load_dotenv
from logger_config import get_logger

# from summariser.clusterer  import cluster_articles
from summariser.event_extractor   import extract_events_batch
from summariser.semantic_clusterer import cluster_by_event
from summariser.summariser import summarise_cluster

load_dotenv()
logger = get_logger(__name__)
r = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))

SUMMARY_TTL     = 60 * 60 * 6   # 6 hours
API_CALL_DELAY  = 5            # seconds between Claude calls — avoid burst


def run_summariser_pipeline() -> list[dict]:
    logger.info("=== Tier 3 summariser pipeline start ===")

    # 1. Load crawled articles from Redis
    raw_articles = r.get("crawl:articles")
    if not raw_articles:
        logger.warning("No crawled articles in Redis — run Tier 2 first")
        return []
    articles = json.loads(raw_articles)
    logger.info(f"Loaded {len(articles)} articles from Redis")

    # Step 1 — Event extraction (LLM call 1: cheap 8B model)
    articles_with_events = extract_events_batch(articles, delay=0.3)
    print("5 secs delay")
    # Step 2 — Semantic clustering (local embeddings, no API cost)
    clusters = cluster_by_event(articles_with_events, similarity_threshold=0.72)
    logger.info(f"Processing {len(clusters)} semantic clusters")

    # Step 3 — Summarise each cluster (LLM call 2: quality 70B model)
    # 2. Load topic seeds for cluster context
    raw_seeds = r.get("discovery:topic_seeds")
    topic_seeds = json.loads(raw_seeds) if raw_seeds else []
    seed_domains = {s["entity"]: s.get("domain_count", 0) for s in topic_seeds}

    # 3. Cluster articles into story groups
    # clusters = cluster_articles(articles, topic_seeds)
    # logger.info(f"Processing {len(clusters)} clusters")

    # 4. Summarise each cluster via Claude API
    summaries = []
    for i, cluster in enumerate(clusters, 1):
        logger.info(f"[{i}/{len(clusters)}] Calling API for: {cluster.topic_entity}")

        summary_data = summarise_cluster(
            cluster_entity = cluster.topic_entity,
            combined_text  = cluster.combined_text,
            domains        = cluster.domains,
        )

        # Clean category — take first one if comma-separated
        raw_category = summary_data.get("category", "World")
        clean_category = raw_category.split(",")[0].strip()
        summary_data["category"] = clean_category

        # Merge cluster metadata with AI summary
        full_summary = {
            # AI-generated fields
            "headline":           summary_data.get("headline", ""),
            "summary":            summary_data.get("summary", ""),
            "bullets":            summary_data.get("bullets", []),
            "category":           summary_data.get("category", "World"),
            "regions":            summary_data.get("regions", []),
            "sentiment":          summary_data.get("sentiment", "neutral"),
            "contradiction_flag": summary_data.get("contradiction_flag", False),
            "contradiction_note": summary_data.get("contradiction_note", ""),
            # Cluster metadata
            "cluster_id":         cluster.cluster_id,
            "topic_entity":       cluster.topic_entity,
            "image_url":          cluster.image_url,
            "domain_count":       len(cluster.domains),
            "domains":            cluster.domains,
            "sources": [
                {
                    "domain": art.get("domain", ""),
                    "url":    art.get("url", ""),
                    "title":  art.get("title", ""),
                }
                for art in cluster.articles
            ],
            "published": next(
                (art.get("published") for art in cluster.articles if art.get("published")),
                ""
            ),
            # Include event sentences for debugging
            "event_sentences": [
                a.get("event", {}).get("event_sentence", "") for a in cluster.articles
            ],
        }
        summaries.append(full_summary)

        # Polite delay between API calls
        if i < len(clusters):
            time.sleep(API_CALL_DELAY)

    # 5. Store in Redis
    r.setex("summariser:stories", SUMMARY_TTL, json.dumps(summaries))
    logger.info(f"Stored {len(summaries)} stories → summariser:stories (TTL 6h)")

    return summaries


if __name__ == "__main__":
    stories = run_summariser_pipeline()

    print(f"\n{'='*65}")
    print(f"  TIER 3 RESULTS — {len(stories)} story summaries")
    print(f"{'='*65}")

    for story in stories:
        flag = " ⚠ CONTRADICTION" if story.get("contradiction_flag") else ""
        print(f"\n{'─'*65}")
        print(f"  {story['headline']}{flag}")
        print(f"  [{story['category']}] {', '.join(story['regions'][:3])}")
        print(f"  {story['summary'][:120]}")
        print(f"  • {story['bullets'][0] if story['bullets'] else ''}")
        print(f"  Cluster size: {len(story['sources'])} Sources: {', '.join(story['domains'][:4])}")
        print(f"  image: {'yes' if story['image_url'] else 'no'}")