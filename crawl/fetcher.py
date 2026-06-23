from dataclasses import dataclass
from typing import Optional

import requests
import trafilatura

from logger_config import get_logger

logger = get_logger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; NewsIntelligence/1.0; research)",
    "Accept": "text/html,application/xhtml+xml,*/*",
    "Accept-Language": "en-US,en;q=0.9",
}


@dataclass
class FetchResult:
    url: str
    html: Optional[str]
    method: str
    success: bool


def fetch_with_requests(url: str) -> FetchResult:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=12, allow_redirects=True)
        resp.raise_for_status()
        html = resp.text
        if len(html) < 500 or "enable javascript" in html.lower():
            return FetchResult(url, html, "requests", False)
        return FetchResult(url, html, "requests", True)
    except Exception as e:
        logger.warning(f"Requests failed {url[:70]}: {e}")
        return FetchResult(url, None, "requests", False)


def fetch_with_playwright(url: str) -> FetchResult:
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_extra_http_headers({"User-Agent": HEADERS["User-Agent"]})
            page.goto(url, timeout=20000, wait_until="domcontentloaded")
            page.wait_for_timeout(2000)
            html = page.content()
            browser.close()
            return FetchResult(url, html, "playwright", True)
    except Exception as e:
        logger.warning(f"Playwright failed {url[:70]}: {e}")
        return FetchResult(url, None, "playwright", False)


def smart_fetch(url: str) -> FetchResult:
    """
    Tier A: requests -> quick extraction check.
    Tier C: Playwright only if extracted text < 200 chars.
    """
    result = fetch_with_requests(url)
    if result.success and result.html:
        quick_check = trafilatura.extract(result.html) or ""
        if len(quick_check) >= 200:
            return result
        logger.debug(f"Thin content ({len(quick_check)}c), escalating: {url[:60]}")
    return fetch_with_playwright(url)
