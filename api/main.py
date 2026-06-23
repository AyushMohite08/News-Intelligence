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


def _load_stories() -> list[dict]:
    raw = r.get("summariser:stories")
    if not raw:
        return []
    return json.loads(raw)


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

    if region:
        stories = [
            s for s in stories
            if any(region.lower() in r_.lower() for r_ in s.get("regions", []))
        ]

    return {
        "count":   len(stories[:limit]),
        "stories": stories[:limit],
    }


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