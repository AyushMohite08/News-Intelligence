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


def _whole_word_match(entity: str, text: str) -> bool:
    """Match entity as whole word only — prevents 'Nino' matching 'El Nino'."""
    pattern = r"\b" + re.escape(entity) + r"\b"
    return bool(re.search(pattern, text, re.IGNORECASE))


def _cluster_coherence(articles: list[dict], entity: str) -> float:
    """
    Returns fraction of articles whose TITLE contains the entity.
    Low coherence = articles got pulled in by weak body matches.
    """
    if not articles:
        return 0.0
    title_hits = sum(
        1 for a in articles
        if _whole_word_match(entity, a.get("title", ""))
    )
    return title_hits / len(articles)


def cluster_articles(
    articles: list[dict],
    topic_seeds: list[dict],
    max_articles_per_cluster: int = 5,
    max_chars_per_article: int = 800,
    min_coherence: float = 0.5,      # at least 50% of articles must title-match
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
        body_lower  = article.get("body", "").lower()[:400]

        best_entity = None
        best_score  = 0

        for seed in topic_seeds:
            entity      = seed["entity"]
            entity_lower = entity.lower()

            # Title match scores higher than body match
            # Title whole-word match — strong signal
            title_hit = _whole_word_match(entity, title)
            # Body whole-word match — weak signal
            body_hit  = _whole_word_match(entity, body)

            if not title_hit and not body_hit:
                continue

            # Score: domain_count base + big boost for title hit
            score = seed.get("domain_count", 0)
            if title_hit:
                score += 15   # strong boost for title match

            if score > best_score:
                best_score  = score
                best_entity = entity

        # Only assign if title actually contains the entity
        # This prevents weak body matches pulling unrelated articles in
        if best_entity and best_entity.lower() in title_lower:
            entity_articles[best_entity].append(article)
        # Weak body-only match: only assign if very high domain backing
        elif best_entity and best_score > 8:
            entity_articles[best_entity].append(article)
        else:
            entity_articles["General"].append(article)

    clusters = []
    for entity, arts in entity_articles.items():
        seed = seed_map.get(entity, {})
        domain_count = seed.get("domain_count", 0)

        # Drop clusters with low coherence — mixed topic articles
        coherence = _cluster_coherence(arts, entity)
        if coherence < min_coherence and len(arts) > 1:
            logger.debug(f"Low coherence cluster dropped: {entity} ({coherence:.2f})")
            continue

        # Skip weak single-article clusters with no multi-domain backing
        if len(arts) == 1 and domain_count < 1:
            logger.debug(f"Skipping weak cluster: {entity} (1 article, domain_count={domain_count})")
            continue

        # Cap articles per cluster
        arts = arts[:max_articles_per_cluster]

        # Build combined text — only from articles that title-match
        title_matched = [a for a in arts if _whole_word_match(entity, a.get("title",""))]
        source_arts   = title_matched if title_matched else arts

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