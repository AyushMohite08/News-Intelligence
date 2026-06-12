# summariser/clusterer.py
from dataclasses import dataclass, field
from collections import defaultdict
from logger_config import get_logger

logger = get_logger(__name__)


@dataclass
class ArticleCluster:
    cluster_id: str
    topic_entity: str          # the NER entity that anchors this cluster
    articles: list[dict]       # raw article dicts from crawl:articles
    combined_text: str         # truncated body text for the API prompt
    image_url: str             # best image found across articles
    domains: list[str]         # unique domains in this cluster


def _slug(text: str) -> str:
    """Simple slug for cluster IDs."""
    import re
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50]


def cluster_articles(
    articles: list[dict],
    topic_seeds: list[dict],
    max_articles_per_cluster: int = 5,
    max_chars_per_article: int = 800,
) -> list[ArticleCluster]:
    """
    Assign each article to its best matching topic seed entity.
    One cluster per entity that has at least 2 articles.
    Single-article clusters are kept only if domain_count >= 2 in seeds
    (meaning multiple publishers verified it even if we only crawled one).
    """
    # Build entity → seed mapping for domain_count lookup
    seed_map = {s["entity"]: s for s in topic_seeds}

    # Assign articles to entities
    entity_articles: dict[str, list[dict]] = defaultdict(list)

    for article in articles:
        title_lower = article.get("title", "").lower()
        body_lower  = article.get("body", "").lower()
        search_text = title_lower + " " + body_lower[:300]

        best_entity = None
        best_count  = 0

        for seed in topic_seeds:
            entity = seed["entity"]
            if entity.lower() in search_text:
                # Prefer entities with more domain coverage
                count = seed.get("domain_count", 0)
                if count > best_count:
                    best_count  = count
                    best_entity = entity

        if best_entity:
            entity_articles[best_entity].append(article)
        else:
            # Unmatched articles go to a catch-all "General" cluster
            entity_articles["General"].append(article)

    clusters = []
    for entity, arts in entity_articles.items():
        seed = seed_map.get(entity, {})
        domain_count = seed.get("domain_count", 0)

        # Skip weak single-article clusters with no multi-domain backing
        if len(arts) == 1 and domain_count < 2:
            logger.debug(f"Skipping weak cluster: {entity} (1 article, domain_count={domain_count})")
            continue

        # Cap articles per cluster
        arts = arts[:max_articles_per_cluster]

        # Build combined text for prompt — truncate each article body
        combined_parts = []
        for i, art in enumerate(arts, 1):
            snippet = art.get("body", "")[:max_chars_per_article]
            combined_parts.append(
                f"[Source {i}: {art.get('domain','unknown')}]\n"
                f"Title: {art.get('title','')}\n"
                f"{snippet}\n"
            )
        combined_text = "\n---\n".join(combined_parts)

        # Pick best image: prefer articles with images, highest word count first
        image_url = ""
        for art in sorted(arts, key=lambda x: x.get("word_count", 0), reverse=True):
            if art.get("image_url"):
                image_url = art["image_url"]
                break

        domains = list({art.get("domain", "") for art in arts if art.get("domain")})

        clusters.append(ArticleCluster(
            cluster_id=_slug(entity),
            topic_entity=entity,
            articles=arts,
            combined_text=combined_text,
            image_url=image_url,
            domains=domains,
        ))

    # Sort by article count descending (more coverage = more important)
    clusters.sort(key=lambda c: len(c.articles), reverse=True)
    logger.info(f"Clustering: {len(articles)} articles → {len(clusters)} clusters")
    return clusters