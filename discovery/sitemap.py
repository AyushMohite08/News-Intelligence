# discovery/sitemap.py
import requests
import gzip
import xml.etree.ElementTree as ET
import feedparser
from calendar import timegm
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass
from typing import List, Optional
from logger_config import get_logger
from discovery.seriousness import filter_serious

logger = get_logger(__name__)

# ==================== TRUSTED PUBLISHER LIST (20+ sources) ====================
SITEMAP_SOURCES = [

    # ── WORLD / POLITICS (6h — fast breaking news) ────────────────────────
    {"domain": "apnews.com",          "url": "https://apnews.com/sitemap.xml",                                                                         "trust": 0.97, "max_age_hours": 6},
    {"domain": "bbc.com",             "url": "https://www.bbc.com/sitemaps/https-sitemap-com-news-1.xml",                                              "trust": 0.95, "max_age_hours": 6},
    {"domain": "theguardian.com",     "url": "https://www.theguardian.com/sitemaps/news.xml",                                                          "trust": 0.92, "max_age_hours": 6},
    {"domain": "aljazeera.com",       "url": "https://www.aljazeera.com/xml/rss/all.xml",                                                              "trust": 0.88, "max_age_hours": 6},
    {"domain": "dw.com",              "url": "https://rss.dw.com/rdf/rss-en-all",                                                                      "trust": 0.89, "max_age_hours": 6},
    {"domain": "nytimes.com",         "url": "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml",                                              "trust": 0.95, "max_age_hours": 6},
    {"domain": "wsj.com",             "url": "https://feeds.content.dowjones.io/public/rss/RSSWorldNews",                                              "trust": 0.94, "max_age_hours": 6},
    {"domain": "reuters.com",         "url": "https://www.reuters.com/graphics/sitemap.xml",                                                           "trust": 0.98, "max_age_hours": 6},

    # Google News — World (broad EN-IN feed, updates every few minutes)
    {"domain": "news.google.com",     "url": "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en",                                                  "trust": 0.80, "max_age_hours": 3},

    # ── INDIA (12h — moderate pace) ───────────────────────────────────────
    {"domain": "ndtv.com",            "url": "https://feeds.feedburner.com/ndtvnews-top-stories",                                                       "trust": 0.85, "max_age_hours": 12},
    {"domain": "thehindu.com",        "url": "https://www.thehindu.com/news/feeder/default.rss",                                                       "trust": 0.90, "max_age_hours": 12},
    {"domain": "indianexpress.com",   "url": "https://indianexpress.com/sitemap.xml",                                                                  "trust": 0.87, "max_age_hours": 12},
    {"domain": "timesofindia.com",    "url": "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",                                             "trust": 0.83, "max_age_hours": 12},
    {"domain": "hindustantimes.com",  "url": "https://www.hindustantimes.com/feeds/rss/india/rssfeed.xml",                                             "trust": 0.84, "max_age_hours": 12},

    # Google News — India specific
    {"domain": "news.google.com",     "url": "https://news.google.com/rss/topics/CAAqKggKIiRDQkFTRlFvSUwyMHZNRGx6TVdZU0JXVnVMVWRDR2dKSlRpZ0FQAQ?hl=en-IN&gl=IN&ceid=IN%3Aen", "trust": 0.80, "max_age_hours": 6},

    # ── TECHNOLOGY (24h — slower cycle) ───────────────────────────────────
    {"domain": "techcrunch.com",      "url": "https://techcrunch.com/news-sitemap.xml",                                                                "trust": 0.88, "max_age_hours": 24},
    {"domain": "theverge.com",        "url": "https://www.theverge.com/rss/index.xml",                                                                 "trust": 0.86, "max_age_hours": 24},
    {"domain": "arstechnica.com",     "url": "https://feeds.arstechnica.com/arstechnica/index",                                                        "trust": 0.87, "max_age_hours": 24},

    # Google News — Technology
    {"domain": "news.google.com",     "url": "https://news.google.com/rss/search?q=technology+news&hl=en-IN&gl=IN&ceid=IN:en",                        "trust": 0.78, "max_age_hours": 12},

    # ── BUSINESS / FINANCE (12h) ──────────────────────────────────────────
    {"domain": "cnbc.com",            "url": "https://www.cnbc.com/id/100003114/device/rss/rss.html",                                                  "trust": 0.88, "max_age_hours": 12},
    {"domain": "business-standard.com","url": "https://www.business-standard.com/rss/home_page_top_stories.rss",                                       "trust": 0.89, "max_age_hours": 12},
    {"domain": "livemint.com",        "url": "https://www.livemint.com/rss/news",                                                                      "trust": 0.85, "max_age_hours": 12},
    {"domain": "wsj.com",             "url": "https://feeds.content.dowjones.io/public/rss/RSSWSJD",                                                   "trust": 0.94, "max_age_hours": 12},

    # ── SCIENCE / HEALTH (48h — weekly publication cycles) ────────────────
    {"domain": "sciencedaily.com",    "url": "https://www.sciencedaily.com/rss/all.xml",                                                               "trust": 0.88, "max_age_hours": 48},
    {"domain": "nature.com",          "url": "https://www.nature.com/nature.rss",                                                                      "trust": 0.96, "max_age_hours": 48},
    {"domain": "newscientist.com",    "url": "https://www.newscientist.com/feed/home/",                                                                "trust": 0.90, "max_age_hours": 48},
    {"domain": "healthline.com",      "url": "https://www.healthline.com/rss/health-news",                                                             "trust": 0.82, "max_age_hours": 24},

    # ── SPORTS (12h — results and transfers) ──────────────────────────────
    {"domain": "espn.com",            "url": "https://www.espn.com/espn/rss/news",                                                                     "trust": 0.88, "max_age_hours": 12},
    {"domain": "bbc-sport",           "url": "https://feeds.bbci.co.uk/sport/rss.xml",                                                                 "trust": 0.93, "max_age_hours": 12},
    {"domain": "skysports.com",       "url": "https://www.skysports.com/rss/12040",                                                                    "trust": 0.87, "max_age_hours": 12},
    {"domain": "cricbuzz.com",        "url": "https://www.cricbuzz.com/rss-feeds/cricket-news",                                                        "trust": 0.85, "max_age_hours": 6},
    {"domain": "wsj.com",             "url": "https://feeds.content.dowjones.io/public/rss/rsssportsfeed",                                             "trust": 0.90, "max_age_hours": 12},
]

NS = {
    "sitemap": "http://www.sitemaps.org/schemas/sitemap/0.9",
    "news":    "http://www.google.com/schemas/sitemap-news/0.9",
}

@dataclass
class SitemapArticle:
    url: str
    title: str
    published: Optional[datetime]
    domain: str
    trust_score: float

def fetch_sitemap(source: dict, max_age_hours: int = 6) -> List[SitemapArticle]:
    """Single source fetch with gzip + RSS + sitemap_index support."""
    articles = []
    # Use source-specific window if defined, else use the passed default
    effective_hours = source.get("max_age_hours", max_age_hours)
    cutoff = datetime.now(timezone.utc) - timedelta(hours=effective_hours)

    try:
        resp = requests.get(
            source["url"],
            timeout=12,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; NewsIntelligence/1.0; research)",
                "Accept": "application/xml, application/rss+xml, text/xml, */*",
            }
        )
        resp.raise_for_status()
    except Exception as e:
        logger.warning(f"Failed to fetch {source['domain']}: {e}")
        return articles

    raw_content = resp.content
    content_type = resp.headers.get("content-type", "")

    # Detect gzip by payload bytes, not URL suffix.
    if source["url"].endswith(".gz") or "gzip" in content_type:
        if raw_content[:2] == b"\x1f\x8b":
            try:
                raw_content = gzip.decompress(raw_content)
            except Exception as e:
                logger.warning(f"Gzip failed for {source['domain']}: {e}")
                return articles

    decoded = raw_content.decode("utf-8", errors="replace").lstrip()
    is_rss = decoded[:500].find("<rss") != -1 or \
             decoded[:500].find("<feed") != -1 or \
             decoded[:500].find("<rdf:RDF") != -1   # covers RDF/RSS 1.0 format used by some older feeds

    if is_rss:
        return _parse_rss(decoded, source, cutoff)
    else:
        return _parse_sitemap_xml(raw_content, source, cutoff)


def _parse_rss(content: str, source: dict, cutoff: datetime) -> List[SitemapArticle]:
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
                pass
        if published and published < cutoff:
            continue
        if url and title:
            articles.append(SitemapArticle(url, title, published, source["domain"], source["trust"]))
    logger.debug(f"RSS parsed: {len(articles)} from {source['domain']}")
    return articles


def _parse_sitemap_xml(raw_content: bytes, source: dict, cutoff: datetime) -> List[SitemapArticle]:
    articles = []
    try:
        root = ET.fromstring(raw_content)
    except ET.ParseError as e:
        logger.warning(f"XML parse error {source['domain']}: {e}")
        return articles

    # Handle sitemap index (nested sitemaps)
    index_sitemaps = root.findall(".//sitemap:sitemap/sitemap:loc", NS)
    if index_sitemaps:
        logger.info(f"{source['domain']} is sitemap index — scanning for news sub-sitemap")
        candidates = [elem.text for elem in index_sitemaps[:10] if elem.text]
        news_candidates = [url for url in candidates if "news" in url.lower()]
        chosen = (news_candidates or candidates)[:3]

        for loc in chosen:
            sub_source = {**source, "url": loc}
            result = fetch_sitemap(sub_source)
            if result:
                return result
        return articles

    for url_elem in root.findall(".//sitemap:url", NS):
        loc = url_elem.findtext("sitemap:loc", namespaces=NS)
        title_elem = url_elem.find(".//news:title", NS)
        pub_elem = url_elem.find(".//news:publication_date", NS)

        if not loc:
            continue

        title = (title_elem.text.strip() if title_elem is not None and title_elem.text else "")
        published = None
        if pub_elem is not None and pub_elem.text:
            try:
                published = datetime.fromisoformat(pub_elem.text.replace("Z", "+00:00"))
            except ValueError:
                pass

        if published and published < cutoff:
            continue

        articles.append(SitemapArticle(loc, title, published, source["domain"], source["trust"]))

    logger.debug(f"Sitemap parsed: {len(articles)} from {source['domain']}")
    return articles


def fetch_all_sitemaps(max_age_hours: int = 24) -> List[SitemapArticle]:
    """Main entry point — fetch from all sources + apply seriousness filter."""
    logger.info("=== Starting sitemap crawler ===")
    all_articles = []

    for source in SITEMAP_SOURCES:
        articles = fetch_sitemap(source, max_age_hours)
        all_articles.extend(articles)

    logger.info(f"Raw articles fetched: {len(all_articles)}")

    serious_title_set = set(filter_serious([a.title for a in all_articles if a.title]))
    serious_articles = [a for a in all_articles if a.title in serious_title_set]

    logger.info(f"After seriousness filter: {len(serious_articles)} kept from {len(all_articles)}")
    logger.info(f"Domains covered: {len({a.domain for a in serious_articles})}")
    return serious_articles