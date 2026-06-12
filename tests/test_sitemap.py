from discovery.sitemap import SITEMAP_SOURCES, fetch_all_sitemaps, fetch_sitemap
from conftest import require_integration


def test_single_sitemap():
    require_integration()

    source = next(source for source in SITEMAP_SOURCES if source["domain"] == "apnews.com")
    articles = fetch_sitemap(source, max_age_hours=24)
    assert len(articles) > 0
    assert all(article.url.startswith("https://") for article in articles)
    assert all(article.title for article in articles)


def test_all_sitemaps():
    require_integration()

    articles = fetch_all_sitemaps(max_age_hours=24)
    assert len(articles) > 50
    domains = {article.domain for article in articles}
    assert len(domains) >= 5
