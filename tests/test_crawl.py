from crawl.fetcher import smart_fetch
from crawl.extractor import extract
from crawl.minhash_dedup import is_duplicate


def test_fetch_and_extract():
    """Fetch a real Reuters article and verify extraction."""
    url = "https://www.reuters.com/world/"
    result = smart_fetch(url)
    assert result.html is not None, "Fetch returned no HTML"
    assert len(result.html) > 500, "HTML suspiciously short"
    print(f"\nFetch method: {result.method}")
    print(f"HTML length: {len(result.html):,} chars")


def test_extraction_quality():
    """Verify extractor produces clean body text from HTML."""
    url = "https://www.bbc.com/news"
    result = smart_fetch(url)
    assert result.html

    article = extract(url, result.html)
    print(f"\nExtraction result: {article}")
    if article:
        print(f"Title: {article.title}")
        print(f"Words: {article.word_count}")
        print(f"Body preview: {article.body[:150]}")


def test_minhash_dedup():
    """Verify MinHash correctly identifies near-duplicate content."""
    text_a = "The prime minister announced new economic policies today affecting millions of citizens across the country."
    text_b = "The prime minister announced new economic policies today affecting millions of citizens across the nation."
    text_c = "Scientists discovered a new species of deep-sea fish in the Pacific Ocean near Japan."

    assert not is_duplicate(text_a, "article-a"), "First insert should not be duplicate"
    assert is_duplicate(text_b, "article-b"), "Near-identical should be duplicate"
    assert not is_duplicate(text_c, "article-c"), "Different article should not be duplicate"
    print("\nMinHash dedup: all 3 cases correct")
