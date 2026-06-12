import re
from collections import defaultdict
from dataclasses import dataclass

from core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class ArticleCluster:
    cluster_id: str
    topic_entity: str
    articles: list[dict]
    combined_text: str
    image_url: str
    domains: list[str]


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50]


def cluster_articles(
    articles: list[dict],
    topic_seeds: list[dict],
    max_articles_per_cluster: int = 5,
    max_chars_per_article: int = 800,
) -> list[ArticleCluster]:
    seed_map = {seed["entity"]: seed for seed in topic_seeds}
    entity_articles: dict[str, list[dict]] = defaultdict(list)

    for article in articles:
        title_lower = article.get("title", "").lower()
        body_lower = article.get("body", "").lower()
        search_text = f"{title_lower} {body_lower[:300]}"

        best_entity = None
        best_count = 0

        for seed in topic_seeds:
            entity = seed["entity"]
            if entity.lower() not in search_text:
                continue

            domain_count = seed.get("domain_count", 0)
            if domain_count > best_count:
                best_entity = entity
                best_count = domain_count

        entity_articles[best_entity or "General"].append(article)

    clusters = []
    for entity, grouped_articles in entity_articles.items():
        seed = seed_map.get(entity, {})
        domain_count = seed.get("domain_count", 0)

        if len(grouped_articles) == 1 and domain_count < 2:
            logger.debug(
                "Skipping weak cluster: %s (1 article, domain_count=%s)",
                entity,
                domain_count,
            )
            continue

        cluster_articles_subset = grouped_articles[:max_articles_per_cluster]
        combined_parts = []
        for index, article in enumerate(cluster_articles_subset, 1):
            snippet = article.get("body", "")[:max_chars_per_article]
            combined_parts.append(
                f"[Source {index}: {article.get('domain', 'unknown')}]\n"
                f"Title: {article.get('title', '')}\n"
                f"{snippet}\n"
            )

        image_url = ""
        for article in sorted(
            cluster_articles_subset,
            key=lambda article: article.get("word_count", 0),
            reverse=True,
        ):
            if article.get("image_url"):
                image_url = article["image_url"]
                break

        domains = sorted(
            {
                article.get("domain", "")
                for article in cluster_articles_subset
                if article.get("domain")
            }
        )

        clusters.append(
            ArticleCluster(
                cluster_id=_slug(entity),
                topic_entity=entity,
                articles=cluster_articles_subset,
                combined_text="\n---\n".join(combined_parts),
                image_url=image_url,
                domains=domains,
            )
        )

    clusters.sort(key=lambda cluster: len(cluster.articles), reverse=True)
    logger.info("Clustering: %s articles -> %s clusters", len(articles), len(clusters))
    return clusters
