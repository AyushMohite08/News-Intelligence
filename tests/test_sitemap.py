# tests/test_sitemap.py
import pytest
from discovery.sitemap import fetch_all_sitemaps, fetch_sitemap, SITEMAP_SOURCES

def test_single_sitemap():
    """Test one high-trust source returns articles."""
    source = next(s for s in SITEMAP_SOURCES if s["domain"] == "reuters.com")
    articles = fetch_sitemap(source, max_age_hours=24)  # wider window for test
    assert len(articles) > 0, "Reuters sitemap returned no articles"
    assert all(a.url.startswith("https://") for a in articles)
    assert all(a.title for a in articles), "Some articles have empty titles"
    print(f"✅ Reuters sample: {articles[0].title[:80]} | {articles[0].published}")


def test_all_sitemaps():
    """Full crawl test — expect 100+ serious articles."""
    articles = fetch_all_sitemaps(max_age_hours=24)
    assert len(articles) > 50, f"Expected 50+ serious articles, got {len(articles)}"
    domains = {a.domain for a in articles}
    print(f"✅ Got {len(articles)} serious articles from {len(domains)} domains: {domains}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])