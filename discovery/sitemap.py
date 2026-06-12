import gzip
import xml.etree.ElementTree as ET
from calendar import timegm
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

import feedparser
import requests

from core.logging import get_logger
from discovery.seriousness import filter_serious

logger = get_logger(__name__)

REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; NewsIntelligence/1.0; research)",
    "Accept": "application/xml, application/rss+xml, text/xml, */*",
}

SITEMAP_SOURCES = [
    {"domain": "apnews.com", "url": "https://apnews.com/sitemap.xml", "trust": 0.97},
    {"domain": "bbc.com", "url": "https://www.bbc.com/sitemaps/https-sitemap-com-news-1.xml", "trust": 0.95},
    {"domain": "theguardian.com", "url": "https://www.theguardian.com/sitemaps/news.xml", "trust": 0.92},
    {"domain": "ndtv.com", "url": "https://feeds.feedburner.com/ndtvnews-top-stories", "trust": 0.85},
    {"domain": "indianexpress.com", "url": "https://indianexpress.com/sitemap.xml", "trust": 0.87},
    {"domain": "timesofindia.com", "url": "https://timesofindia.indiatimes.com/rssfeedstopstories.cms", "trust": 0.83},
    {"domain": "thehindu.com", "url": "https://www.thehindu.com/news/feeder/default.rss", "trust": 0.90},
    {"domain": "hindustantimes.com", "url": "https://www.hindustantimes.com/feeds/rss/india/rssfeed.xml", "trust": 0.84},
    {"domain": "techcrunch.com", "url": "https://techcrunch.com/news-sitemap.xml", "trust": 0.88},
    {"domain": "theverge.com", "url": "https://www.theverge.com/rss/index.xml", "trust": 0.86},
    {"domain": "arstechnica.com", "url": "https://feeds.arstechnica.com/arstechnica/index", "trust": 0.87},
    {"domain": "cnbc.com", "url": "https://www.cnbc.com/id/100003114/device/rss/rss.html", "trust": 0.88},
    {"domain": "aljazeera.com", "url": "https://www.aljazeera.com/xml/rss/all.xml", "trust": 0.88},
    {"domain": "dw.com", "url": "https://rss.dw.com/rdf/rss-en-all", "trust": 0.89},
    {"domain": "sciencedaily.com", "url": "https://www.sciencedaily.com/rss/all.xml", "trust": 0.88},
    {"domain": "nature.com", "url": "https://www.nature.com/nature.rss", "trust": 0.96},
]

NS = {
    "sitemap": "http://www.sitemaps.org/schemas/sitemap/0.9",
    "news": "http://www.google.com/schemas/sitemap-news/0.9",
}


@dataclass
class SitemapArticle:
    url: str
    title: str
    published: Optional[datetime]
    domain: str
    trust_score: float


def fetch_sitemap(source: dict, max_age_hours: int = 6) -> list[SitemapArticle]:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)

    try:
        response = requests.get(
            source["url"],
            timeout=12,
            headers=REQUEST_HEADERS,
        )
        response.raise_for_status()
    except Exception as exc:
        logger.warning("Failed to fetch %s: %s", source["domain"], exc)
        return []

    raw_content = response.content
    content_type = response.headers.get("content-type", "")

    if source["url"].endswith(".gz") or "gzip" in content_type:
        if raw_content[:2] == b"\x1f\x8b":
            try:
                raw_content = gzip.decompress(raw_content)
            except Exception as exc:
                logger.warning("Gzip failed for %s: %s", source["domain"], exc)
                return []

    decoded = raw_content.decode("utf-8", errors="replace")
    if "<rss" in decoded[:300] or "<feed" in decoded[:300]:
        return _parse_rss(decoded, source, cutoff)
    return _parse_sitemap_xml(raw_content, source, cutoff)


def _parse_rss(content: str, source: dict, cutoff: datetime) -> list[SitemapArticle]:
    articles = []
    feed = feedparser.parse(content)

    for entry in feed.entries:
        title = entry.get("title", "").strip()
        url = entry.get("link", "")
        published = None

        if hasattr(entry, "published_parsed") and entry.published_parsed:
            try:
                published = datetime.fromtimestamp(timegm(entry.published_parsed), tz=timezone.utc)
            except Exception:
                published = None

        if published and published < cutoff:
            continue
        if url and title:
            articles.append(
                SitemapArticle(
                    url=url,
                    title=title,
                    published=published,
                    domain=source["domain"],
                    trust_score=source["trust"],
                )
            )

    logger.debug("RSS parsed: %s from %s", len(articles), source["domain"])
    return articles


def _parse_sitemap_xml(raw_content: bytes, source: dict, cutoff: datetime) -> list[SitemapArticle]:
    try:
        root = ET.fromstring(raw_content)
    except ET.ParseError as exc:
        logger.warning("XML parse error %s: %s", source["domain"], exc)
        return []

    index_sitemaps = root.findall(".//sitemap:sitemap/sitemap:loc", NS)
    if index_sitemaps:
        logger.info("%s is sitemap index - scanning for news sub-sitemap", source["domain"])
        candidates = [element.text for element in index_sitemaps[:10] if element.text]
        news_candidates = [url for url in candidates if "news" in url.lower()]

        for nested_url in (news_candidates or candidates)[:3]:
            nested_source = {**source, "url": nested_url}
            articles = fetch_sitemap(nested_source)
            if articles:
                return articles
        return []

    articles = []
    for url_element in root.findall(".//sitemap:url", NS):
        location = url_element.findtext("sitemap:loc", namespaces=NS)
        title_element = url_element.find(".//news:title", NS)
        published_element = url_element.find(".//news:publication_date", NS)

        if not location:
            continue

        title = title_element.text.strip() if title_element is not None and title_element.text else ""
        published = None
        if published_element is not None and published_element.text:
            try:
                published = datetime.fromisoformat(published_element.text.replace("Z", "+00:00"))
            except ValueError:
                published = None

        if published and published < cutoff:
            continue

        articles.append(
            SitemapArticle(
                url=location,
                title=title,
                published=published,
                domain=source["domain"],
                trust_score=source["trust"],
            )
        )

    logger.debug("Sitemap parsed: %s from %s", len(articles), source["domain"])
    return articles


def fetch_all_sitemaps(max_age_hours: int = 6) -> list[SitemapArticle]:
    logger.info("=== Starting sitemap crawler ===")

    all_articles = []
    for source in SITEMAP_SOURCES:
        all_articles.extend(fetch_sitemap(source, max_age_hours))

    logger.info("Raw articles fetched: %s", len(all_articles))

    serious_title_set = set(filter_serious([article.title for article in all_articles if article.title]))
    serious_articles = [article for article in all_articles if article.title in serious_title_set]

    logger.info(
        "After seriousness filter: %s kept from %s",
        len(serious_articles),
        len(all_articles),
    )
    logger.info("Domains covered: %s", len({article.domain for article in serious_articles}))
    return serious_articles
