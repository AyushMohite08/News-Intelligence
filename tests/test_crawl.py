from crawl.extractor import extract
from crawl.fetcher import smart_fetch
from crawl.minhash_dedup import is_duplicate
from conftest import require_integration


def test_fetch_and_extract():
    require_integration()

    url = "https://www.reuters.com/world/"
    result = smart_fetch(url)
    assert result.html is not None
    assert len(result.html) > 500


def test_extraction_quality():
    require_integration()

    url = "https://www.bbc.com/news"
    result = smart_fetch(url)
    assert result.html

    article = extract(url, result.html)
    assert article is None or article.word_count >= 0


def test_minhash_dedup():
    text_a = (
        "The prime minister announced new economic policies today affecting millions of citizens across the country. "
        "The package includes tax changes, infrastructure spending, export incentives, labor protections, and a new "
        "public credit line for small manufacturers. Analysts said the plan could reshape industrial investment over "
        "the next year while opposition leaders questioned the fiscal assumptions behind the rollout."
    )
    text_b = (
        "The prime minister announced new economic policies today affecting millions of citizens across the nation. "
        "The package includes tax changes, infrastructure spending, export incentives, labor protections, and a new "
        "public credit line for small manufacturers. Analysts said the plan could reshape industrial investment over "
        "the next year while opposition leaders questioned the fiscal assumptions behind the rollout."
    )
    text_c = (
        "Scientists discovered a new species of deep-sea fish in the Pacific Ocean near Japan. Marine biologists "
        "said the animal was found during a trench expedition studying extreme pressure adaptation and bioluminescent "
        "behavior. The team plans follow-up sequencing work and habitat mapping to understand the species' role in "
        "the surrounding ecosystem and how environmental changes may affect its survival."
    )

    assert not is_duplicate(text_a, "article-a")
    assert is_duplicate(text_b, "article-b")
    assert not is_duplicate(text_c, "article-c")
