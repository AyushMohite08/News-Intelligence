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
    # International wire services
    {"domain": "reuters.com",        "url": "https://www.reuters.com/sitemap/old/1/",                                     "trust": 0.98},
    {"domain": "reuters.com",        "url": "https://www.reuters.com/graphics/sitemap.xml",                               "trust": 0.98},
    {"domain": "apnews.com",         "url": "https://apnews.com/sitemap.xml",                                             "trust": 0.97},

    # Major English broadsheets
    {"domain": "bbc.com",            "url": "https://www.bbc.com/sitemaps/https-sitemap-com-news-1.xml",                  "trust": 0.95},
    {"domain": "theguardian.com",    "url": "https://www.theguardian.com/sitemaps/news.xml",                              "trust": 0.92},
    {"domain": "ft.com",             "url": "https://www.ft.com/news-feed?page=2",                                        "trust": 0.96},
    {"domain": "ft.com",             "url": "https://www.ft.com/news-feed",                                               "trust": 0.96},
    {"domain": "ft.com",             "url": "https://www.ft.com/news-feed?page=3",                                        "trust": 0.96},
    {"domain": "ft.com",             "url": "https://www.ft.com/news-feed?page=4",                                        "trust": 0.96},
    {"domain": "ft.com",             "url": "https://www.ft.com/news-feed?page=5",                                        "trust": 0.96},
    {"domain": "nytimes.com",        "url": "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml",                  "trust": 0.95},
    {"domain": "wsj.com",            "url": "https://feeds.content.dowjones.io/public/rss/RSSWorldNews",                  "trust": 0.94},
    {"domain": "wsj.com",            "url": "https://feeds.content.dowjones.io/public/rss/RSSWSJD",                       "trust": 0.94},
    {"domain": "wsj.com",            "url": "https://feeds.content.dowjones.io/public/rss/rsssportsfeed",                 "trust": 0.94},

    # India — working URLs
    {"domain": "ndtv.com",           "url": "https://feeds.feedburner.com/ndtvnews-top-stories",                          "trust": 0.85},
    {"domain": "indianexpress.com",  "url": "https://indianexpress.com/sitemap.xml",                                      "trust": 0.87},
    {"domain": "timesofindia.com",   "url": "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",                 "trust": 0.83},
    {"domain": "bbc.com",            "url": "https://www.bbc.com/sitemaps/https-sitemap-com-news-1.xml",                  "trust": 0.93},
    # The Hindu — use RSS feed, sitemap is Cloudflare-blocked
    {"domain": "thehindu.com",       "url": "https://www.thehindu.com/news/feeder/default.rss",                           "trust": 0.90},
    # Hindustan Times RSS
    {"domain": "hindustantimes.com", "url": "https://www.hindustantimes.com/feeds/rss/india/rssfeed.xml",                 "trust": 0.84},
    {"domain": "business-standard.com", "url": "https://www.business-standard.com/rss/home_page_top_stories.rss",         "trust": 0.89},
    {"domain": "moneycontrol.com",   "url": "https://www.moneycontrol.com/news/india/",                                   "trust": 0.84},


    # Tech
    {"domain": "techcrunch.com",     "url": "https://techcrunch.com/news-sitemap.xml",                                    "trust": 0.88},
    {"domain": "theverge.com",       "url": "https://www.theverge.com/rss/index.xml",                                     "trust": 0.86},
    {"domain": "arstechnica.com",    "url": "https://feeds.arstechnica.com/arstechnica/index",                            "trust": 0.87},

    # Business
    {"domain": "cnbc.com",           "url": "https://www.cnbc.com/id/100003114/device/rss/rss.html",                      "trust": 0.88},

    # International
    {"domain": "aljazeera.com",      "url": "https://www.aljazeera.com/xml/rss/all.xml",                                  "trust": 0.88},
    {"domain": "dw.com",             "url": "https://rss.dw.com/rdf/rss-en-all",                                          "trust": 0.89},

    # Science
    {"domain": "sciencedaily.com",   "url": "https://www.sciencedaily.com/rss/all.xml",                                   "trust": 0.88},
    {"domain": "nature.com",         "url": "https://www.nature.com/nature.rss",                                          "trust": 0.96},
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
    cutoff = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)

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

    decoded = raw_content.decode("utf-8", errors="replace")
    is_rss = "<rss" in decoded[:300] or "<feed" in decoded[:300]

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