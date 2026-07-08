# summariser/event_extractor.py
import os
import json
import time
import requests
from dotenv import load_dotenv
from logger_config import get_logger
from summariser.model_pool import call_pool

load_dotenv()
logger = get_logger(__name__)

SYSTEM = (
    "You extract structured facts from news article text. "
    "Reply with ONLY a valid JSON object, no markdown, no explanation."
)

def _call_api(prompt: str) -> str:
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user",   "content": prompt},
    ]
    result = call_pool(messages, max_tokens=200)
    if result is None:
        raise RuntimeError("All models failed")
    return result


def extract_event(article: dict) -> dict:
    """
    Extract structured event facts from one article.
    Returns event dict merged into the article dict.
    """
    title = article.get("title", "")
    # Use first 600 chars of body — enough for event facts, cheap on tokens
    body  = article.get("body", "")[:600]

    prompt = f"""Extract the key event facts from this news article.

Title: {title}
Text: {body}

Reply with a valid JSON object matching exactly:
{{
  "event_subject": "Who or what is the main actor (person, org, country)",
  "event_action": "What specifically happened — use a past tense verb phrase",
  "event_object": "Who or what was acted upon (can be empty string)",
  "event_location": "Where this happened (country or city, empty if not mentioned)",
  "event_sentence": "One sentence: subject + action + object + location. This is used for clustering.",
  "is_news_event": true
}}

Rules:
- event_sentence must be specific: 'US and Iran signed ceasefire framework in Oman' not 'Iran news'
- If the article is an opinion, review, or listicle set is_news_event to false
- Keep all values under 15 words each"""

    try:
        raw    = _call_api(prompt)
        result = json.loads(raw.strip())
        return {**article, "event": result}
    except Exception as e:
        logger.warning(f"Event extraction failed for '{title[:50]}': {e}")
        # Fallback: use title as event sentence
        return {**article, "event": {
            "event_subject":  "",
            "event_action":   "",
            "event_object":   "",
            "event_location": "",
            "event_sentence": title,
            "is_news_event":  True,
        }}


def extract_events_batch(articles: list[dict], delay: float = 0.3) -> list[dict]:
    """
    Run event extraction on all articles.
    Filters out non-news-events before returning.
    """
    logger.info(f"Event extraction: processing {len(articles)} articles")
    results = []

    for i, article in enumerate(articles):
        enriched = extract_event(article)
        if enriched.get("event", {}).get("is_news_event", True):
            results.append(enriched)
        else:
            logger.debug(f"Non-news filtered: {article.get('title','')[:60]}")
        # Polite delay — 8B model on Groq is fast but has TPM limits
        if i < len(articles) - 1:
            time.sleep(delay)

    logger.info(f"Event extraction done: {len(results)}/{len(articles)} are news events")
    return results