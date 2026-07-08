# summariser/semantic_clusterer.py
import numpy as np
from dataclasses import dataclass, field
from sentence_transformers import SentenceTransformer
from logger_config import get_logger
import re

logger = get_logger(__name__)

# Load once at module level — 80MB model, CPU inference ~50ms/article
_model = SentenceTransformer("all-MiniLM-L6-v2")


@dataclass
class ArticleCluster:
    cluster_id:    str
    topic_entity:  str
    articles:      list[dict]
    combined_text: str
    image_url:     str
    domains:       list[str]


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50]


def _embed(texts: list[str]) -> np.ndarray:
    """Return L2-normalised embeddings for cosine similarity via dot product."""
    embeddings = _model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
    return embeddings


def _cosine_sim(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity between two normalised vectors."""
    return float(np.dot(a, b))


def cluster_by_event(
    articles: list[dict],
    similarity_threshold: float = 0.68,   # tunable — higher = stricter
    max_per_cluster: int = 6,
    max_chars_per_article: int = 800,
) -> list[ArticleCluster]:
    """
    Cluster articles by semantic similarity of their event_sentence.
    Uses greedy agglomerative clustering — O(n²) but fine for n < 200.

    similarity_threshold:
        0.85+ = very strict, only near-identical events cluster
        0.72  = good balance — same event, different wording
        0.60  = loose, related topics cluster (too loose for news)
    """
    if not articles:
        return []

    # Use event_sentence if available, fall back to title
    sentences = [
        a.get("event", {}).get("event_sentence") or a.get("title", "")
        for a in articles
    ]

    logger.info(f"Embedding {len(sentences)} event sentences...")
    embeddings = _embed(sentences)

    # Greedy clustering: assign each article to first cluster within threshold
    # If no cluster matches, start a new one
    cluster_assignments: list[int] = [-1] * len(articles)
    cluster_centroids:   list[np.ndarray] = []
    cluster_members:     list[list[int]]  = []

    for i in range(len(articles)):
        best_cluster = -1
        best_sim     = similarity_threshold - 0.001  # must exceed threshold

        for ci, centroid in enumerate(cluster_centroids):
            if len(cluster_members[ci]) >= max_per_cluster:
                continue
            sim = _cosine_sim(embeddings[i], centroid)
            if sim > best_sim:
                best_sim     = sim
                best_cluster = ci

        if best_cluster >= 0:
            # Add to existing cluster, update centroid
            cluster_assignments[i] = best_cluster
            cluster_members[best_cluster].append(i)
            # Update centroid as mean of member embeddings
            member_embs = embeddings[cluster_members[best_cluster]]
            new_centroid = member_embs.mean(axis=0)
            norm = np.linalg.norm(new_centroid)
            cluster_centroids[best_cluster] = new_centroid / norm if norm > 0 else new_centroid
        else:
            # New cluster
            new_ci = len(cluster_centroids)
            cluster_assignments[i] = new_ci
            cluster_centroids.append(embeddings[i].copy())
            cluster_members.append([i])

    logger.info(f"Formed {len(cluster_members)} raw clusters from {len(articles)} articles")

    # Build ArticleCluster objects, drop single-article clusters
    clusters = []
    for ci, member_indices in enumerate(cluster_members):
        if len(member_indices) < 1:
            continue

        cluster_arts = [articles[i] for i in member_indices]

        # Pick representative entity: most common event_subject, fallback to domain
        subjects = [
            a.get("event", {}).get("event_subject", "") for a in cluster_arts
            if a.get("event", {}).get("event_subject")
        ]
        if subjects:
            from collections import Counter
            topic_entity = Counter(subjects).most_common(1)[0][0]
        else:
            topic_entity = cluster_arts[0].get("domain", f"cluster-{ci}")

        # Build combined text from all articles in cluster
        parts = []
        for idx, art in enumerate(cluster_arts, 1):
            event = art.get("event", {})
            parts.append(
                f"[Source {idx}: {art.get('domain','unknown')}]\n"
                f"Event: {event.get('event_sentence','')}\n"
                f"Title: {art.get('title','')}\n"
                f"{art.get('body','')[:max_chars_per_article]}\n"
            )
        combined_text = "\n---\n".join(parts)

        # Best image
        image_url = ""
        for art in sorted(cluster_arts, key=lambda x: x.get("word_count", 0), reverse=True):
            if art.get("image_url"):
                image_url = art["image_url"]
                break

        domains = list({a.get("domain","") for a in cluster_arts if a.get("domain")})

        clusters.append(ArticleCluster(
            cluster_id    = _slug(topic_entity),
            topic_entity  = topic_entity,
            articles      = cluster_arts,
            combined_text = combined_text,
            image_url     = image_url,
            domains       = domains,
        ))

    seen_ids: dict[str, int] = {}
    for cluster in clusters:
        base = cluster.cluster_id
        if base in seen_ids:
            seen_ids[base] += 1
            cluster.cluster_id = f"{base}-{seen_ids[base]}"
        else:
            seen_ids[base] = 0

    # Sort by cluster size descending
    clusters.sort(key=lambda c: len(c.articles), reverse=True)
    logger.info(f"Final clusters: {len(clusters)} (threshold={similarity_threshold})")
    return clusters