# api/main.py
import json
import os
import redis
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from logger_config import get_logger

load_dotenv()
logger  = get_logger(__name__)
r       = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
app     = FastAPI(title="News Intelligence API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten this before production
    allow_methods=["GET"],
    allow_headers=["*"],
)

# Target proportions for the generic feed
CATEGORY_QUOTAS = {
    "World":         0.25,
    "Politics":      0.10,
    "India":         0.20,
    "Technology":    0.18,
    "Business":      0.12,
    "Science":       0.08,
    "Health":        0.04,
    "Sports":        0.03,
}


def _load_stories() -> list[dict]:
    raw = r.get("summariser:stories")
    if not raw:
        return []
    return json.loads(raw)


def _apply_quotas(stories: list[dict], total: int) -> list[dict]:
    """
    Apply category quotas to produce a balanced feed.
    Stories with higher domain_count get priority within each bucket.
    Leftover slots filled by remaining stories sorted by domain_count.
    """
    from collections import defaultdict
    import math

    buckets: dict[str, list[dict]] = defaultdict(list)
    for story in stories:
        cat = story.get("category", "World")
        buckets[cat].append(story)

    # Sort each bucket by domain_count descending
    for cat in buckets:
        buckets[cat].sort(key=lambda x: x.get("domain_count", 0), reverse=True)

    result = []
    used_ids = set()

    # Fill quota slots
    for cat, ratio in CATEGORY_QUOTAS.items():
        slots = max(1, math.floor(total * ratio))
        for story in buckets.get(cat, [])[:slots]:
            if story["cluster_id"] not in used_ids:
                result.append(story)
                used_ids.add(story["cluster_id"])

    # Fill remaining slots with whatever's left, sorted by domain_count
    remaining = [s for s in stories if s["cluster_id"] not in used_ids]
    remaining.sort(key=lambda x: x.get("domain_count", 0), reverse=True)
    result.extend(remaining[:total - len(result)])

    return result[:total]


@app.get("/stories")
def get_stories(
    category: str | None = Query(None, description="Filter by category"),
    region:   str | None = Query(None, description="Filter by region"),
    limit:    int        = Query(20,   ge=1, le=60),
):
    """
    Main feed endpoint.
    Optional filters: category (exact), region (case-insensitive substring).
    """
    stories = _load_stories()

    if category:
        stories = [s for s in stories if s.get("category", "").lower() == category.lower()]
        return {"count": len(stories[:limit]), "stories": stories[:limit]}

    if region:
        stories = [
            s for s in stories
            if any(region.lower() in r_.lower() for r_ in s.get("regions", []))
        ]
        return {"count": len(stories[:limit]), "stories": stories[:limit]}

    # Generic feed: apply quotas
    balanced = _apply_quotas(stories, limit)
    return {"count": len(balanced), "stories": balanced}


@app.get("/stories/{cluster_id}")
def get_story(cluster_id: str):
    """Single story detail — includes full source list and body."""
    stories = _load_stories()
    for story in stories:
        if story.get("cluster_id") == cluster_id:
            return story
    return {"error": "story not found"}, 404


@app.get("/categories")
def get_categories():
    """List all categories present in current feed."""
    stories = _load_stories()
    cats    = sorted({s.get("category", "World") for s in stories})
    return {"categories": cats}


@app.get("/health")
def health():
    """Check pipeline status — are Redis keys fresh?"""
    import time
    seeds_ttl    = r.ttl("discovery:topic_seeds")
    articles_ttl = r.ttl("crawl:articles")
    stories_ttl  = r.ttl("summariser:stories")

    return {
        "status": "ok" if stories_ttl > 0 else "stale",
        "stories_ttl_minutes":  round(stories_ttl / 60, 1)  if stories_ttl > 0 else 0,
        "articles_ttl_minutes": round(articles_ttl / 60, 1) if articles_ttl > 0 else 0,
        "seeds_ttl_minutes":    round(seeds_ttl / 60, 1)    if seeds_ttl > 0 else 0,
    }