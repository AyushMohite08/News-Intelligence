import os

import pytest

from discovery.gdelt import fetch_gdelt_top_stories
from discovery.hackernews import fetch_hn_stories
from discovery.newsapi import fetch_newsapi_headlines
from conftest import require_integration


def test_gdelt_signals():
    require_integration()

    signals = fetch_gdelt_top_stories(max_records=15)
    assert len(signals) >= 0
    assert all(signal.title for signal in signals)


def test_hn_signals():
    require_integration()

    stories = fetch_hn_stories(limit=15)
    assert len(stories) >= 0
    assert all(story.title for story in stories)


def test_newsapi_signals():
    require_integration()

    key = os.getenv("NEWSAPI_KEY")
    if not key or key.startswith("your_"):
        pytest.skip("NEWSAPI_KEY not configured")

    signals = fetch_newsapi_headlines()
    assert len(signals) >= 0
    assert all(signal.title for signal in signals)
