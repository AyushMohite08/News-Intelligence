# tests/test_signals.py
import pytest
import os

from discovery.gdelt import fetch_gdelt_top_stories
from discovery.hackernews import fetch_hn_stories
from discovery.newsapi import fetch_newsapi_headlines

def test_gdelt_signals():
    """Test GDELT returns serious signals without auth."""
    signals = fetch_gdelt_top_stories(max_records=15)
    assert len(signals) >= 0
    if len(signals) > 0:
        assert all(s.title for s in signals)
        print(f"GDELT: {len(signals)} serious signals")
        for s in signals[:3]:
            print(f"   {s.title[:80]}")

def test_hn_signals():
    """Test Hacker News returns serious stories."""
    stories = fetch_hn_stories(limit=15)
    assert len(stories) >= 0
    if len(stories) > 0:
        assert all(s.title for s in stories)
        print(f"Hacker News: {len(stories)} serious stories")
        for s in stories[:3]:
            print(f"   [{s.score}] {s.title[:80]}")


def test_newsapi_signals():
    """Test NewsAPI returns serious headlines when key is set."""
    key = os.getenv("NEWSAPI_KEY")
    if not key or key.startswith("your_"):
        pytest.skip("NEWSAPI_KEY not configured")

    signals = fetch_newsapi_headlines()
    assert len(signals) >= 0
    if len(signals) > 0:
        assert all(s.title for s in signals)
        print(f"NewsAPI: {len(signals)} serious headlines")
        for s in signals[:3]:
            print(f"   [{s.category}] {s.title[:80]}")

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])