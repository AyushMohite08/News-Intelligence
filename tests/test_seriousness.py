# tests/test_seriousness.py
import pytest
from discovery.seriousness import is_serious, filter_serious

def test_is_serious_real_news():
    """Test that real news titles are correctly accepted."""
    real_cases = [
        "India and Pakistan agree to partial ceasefire along LoC",
        "RBI raises repo rate by 25 basis points in surprise move",
        "OpenAI CEO Sam Altman testifies before US Senate on AI regulation",
        "Magnitude 6.2 earthquake strikes Nepal, at least 14 dead",
        "Supreme Court rejects bail plea in major corruption scandal",
        "Tesla announces layoffs of 10% workforce amid slowing demand",
        "Government announces new trade agreement with EU",
    ]
    for title in real_cases:
        assert is_serious(title) is True, f"Should be serious but was rejected: {title}"


def test_is_serious_filler():
    """Test that filler, listicles, and opinion pieces are correctly rejected."""
    filler_cases = [
        "10 things you didn't know about ChatGPT in 2026",
        "How to invest in mutual funds the easy way",
        "Opinion: Why Modi's strategy is completely failing",
        "Watch: Viral video of dog reuniting with owner goes viral",
        "Everything you need to know about the new iPhone 18",
        "The complete guide to remote work in 2026",
        "Weekly digest: Top 15 tech stories you must read this week",
        "5 secrets to success that billionaires don't want you to know",
    ]
    for title in filler_cases:
        assert is_serious(title) is False, f"Should be filler but was accepted: {title}"


def test_filter_serious_mixed_input():
    """Test batch filtering with mixed serious and filler titles."""
    mixed_titles = [
        "India Pakistan ceasefire announced",
        "10 things Modi said that surprised everyone",
        "RBI rate hike decision today",
        "How to make money fast in stock market",
        "Government passes new data protection bill",
    ]
    filtered = filter_serious(mixed_titles)
    assert len(filtered) == 3
    assert "India Pakistan ceasefire announced" in filtered
    assert "RBI rate hike decision today" in filtered
    assert "Government passes new data protection bill" in filtered


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])