from dataclasses import dataclass
from typing import Optional

import trafilatura

from logger_config import get_logger

logger = get_logger(__name__)

try:
    from newspaper import Article as Newspaper4kArticle

    NEWSPAPER_OK = True
except ImportError:
    NEWSPAPER_OK = False
    logger.warning("newspaper4k not found - image/author extraction limited")


@dataclass
class ArticleContent:
    url: str
    title: str
    body: str
    image_url: str
    author: str
    published: str
    word_count: int
    domain: str


def _fix_encoding(text: str) -> str:
    """Fix double-encoded UTF-8 that appears as â€˜ instead of '"""
    try:
        return text.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


def extract(url: str, html: str) -> Optional[ArticleContent]:
    if not html:
        return None

    body = trafilatura.extract(
        html,
        include_comments=False,
        include_tables=False,
        favor_precision=True,
    ) or ""

    if len(body) < 100:
        logger.debug(f"Body too short ({len(body)}c): {url[:60]}")
        return None

    title = image_url = author = published = ""

    if NEWSPAPER_OK:
        try:
            art = Newspaper4kArticle(url)
            art.set_html(html)
            art.parse()
            title = art.title or ""
            image_url = art.top_image or ""
            author = ", ".join(art.authors) if art.authors else ""
            published = art.publish_date.isoformat() if art.publish_date else ""
        except Exception as e:
            logger.debug(f"newspaper4k failed {url[:60]}: {e}")

    if not title:
        meta = trafilatura.extract_metadata(html)
        if meta:
            title = meta.title or ""
            image_url = image_url or (meta.image or "")
            author = author or (meta.author or "")

    # Fix encoding issues in the title before returning
    title = _fix_encoding(title) if title else ""

    domain = url.split("/")[2].replace("www.", "") if "//" in url else ""

    return ArticleContent(
        url=url,
        title=title,
        body=body,
        image_url=image_url,
        author=author,
        published=published,
        word_count=len(body.split()),
        domain=domain,
    )
