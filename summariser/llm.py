import json
import os
import time

import requests

from core.logging import get_logger

logger = get_logger(__name__)

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"

GROQ_MODEL = "llama-3.3-70b-versatile"
GEMINI_MODEL = "gemini-2.5-flash"

CATEGORY_OPTIONS = [
    "World",
    "Politics",
    "Business",
    "Technology",
    "Science",
    "Health",
    "Sports",
    "Entertainment",
    "Environment",
    "India",
]

SYSTEM_PROMPT = (
    "You are a news summarisation engine. "
    "You receive article text from multiple sources covering the same story."
)


def _build_prompt(cluster_entity: str, combined_text: str, domains: list[str]) -> str:
    return f"""Summarise the following news articles about "{cluster_entity}".
Sources: {", ".join(domains)}

{combined_text}

Reply with a valid JSON object exactly matching this schema:
{{
  "headline": "A clear, factual headline under 15 words",
  "summary": "Two sentences. First: what happened. Second: why it matters.",
  "bullets": [
    "Most important fact",
    "Second key detail",
    "Third key detail"
  ],
  "category": "One of: {', '.join(CATEGORY_OPTIONS)}",
  "regions": ["List of affected countries or regions"],
  "sentiment": "one of: positive / negative / neutral",
  "contradiction_flag": false,
  "contradiction_note": ""
}}

Rules:
- headline: factual, no clickbait, no opinion words
- summary: past tense, no speculation
- bullets: exactly 3, each under 20 words, factual only
- contradiction_flag: true only if sources significantly disagree on key facts
- regions: use country names, not vague terms like "global"
"""


def _parse_response(raw: str) -> dict:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        parts = cleaned.split("```")
        cleaned = parts[1] if len(parts) > 1 else cleaned
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    return json.loads(cleaned.strip())


def _call_provider(api_url: str, model: str, api_key: str, prompt: str) -> dict:
    response = requests.post(
        api_url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 600,
            "response_format": {"type": "json_object"},
        },
        timeout=30,
    )
    response.raise_for_status()
    raw = response.json()["choices"][0]["message"]["content"]
    return _parse_response(raw)


def _call_groq(prompt: str) -> dict:
    key = os.getenv("GROQ_API_KEY", "")
    if not key:
        raise ValueError("GROQ_API_KEY not set")
    return _call_provider(GROQ_API_URL, GROQ_MODEL, key, prompt)


def _call_gemini(prompt: str) -> dict:
    key = os.getenv("GEMINI_API_KEY", "")
    if not key:
        raise ValueError("GEMINI_API_KEY not set")
    return _call_provider(GEMINI_API_URL, GEMINI_MODEL, key, prompt)


def _fallback_summary(entity: str) -> dict:
    return {
        "headline": f"Developing: {entity}",
        "summary": "Summary unavailable at this time.",
        "bullets": [
            "Story is developing",
            "Check sources for details",
            "Updates expected",
        ],
        "category": "World",
        "regions": [],
        "sentiment": "neutral",
        "contradiction_flag": False,
        "contradiction_note": "",
    }


def summarise_cluster(cluster_entity: str, combined_text: str, domains: list[str]) -> dict:
    prompt = _build_prompt(cluster_entity, combined_text, domains)

    try:
        result = _call_groq(prompt)
        logger.info("[Groq] %s -> %s", cluster_entity, result.get("headline", "")[:55])
        return result
    except requests.HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 429:
            logger.warning("Groq rate limited for '%s' - trying Gemini", cluster_entity)
        else:
            logger.warning("Groq HTTP error for '%s': %s - trying Gemini", cluster_entity, exc)
    except Exception as exc:
        logger.warning("Groq failed for '%s': %s - trying Gemini", cluster_entity, exc)

    time.sleep(1.0)

    try:
        result = _call_gemini(prompt)
        logger.info("[Gemini] %s -> %s", cluster_entity, result.get("headline", "")[:55])
        return result
    except Exception as exc:
        logger.warning("Gemini also failed for '%s': %s", cluster_entity, exc)

    logger.warning("Both providers failed for '%s' - using fallback stub", cluster_entity)
    return _fallback_summary(cluster_entity)
