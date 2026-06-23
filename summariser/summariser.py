# summariser/summariser.py
import os
import json
import time
import requests
from dotenv import load_dotenv
from logger_config import get_logger

load_dotenv()
logger = get_logger(__name__)

GROQ_API_URL   = "https://api.groq.com/openai/v1/chat/completions"
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"

GROQ_MODEL   = "llama-3.3-70b-versatile"
GEMINI_MODEL = "gemini-2.5-flash"          # updated from 2.0

CATEGORY_OPTIONS = [
    "World", "Politics", "Business", "Technology", "Science",
    "Health", "Sports", "Entertainment", "Environment", "India",
]

# System prompt kept minimal — JSON instruction moved into user message
SYSTEM_PROMPT = (
    "You are a news summarisation engine. "
    "You receive article text from multiple sources covering the same story."
)


def _build_prompt(cluster_entity: str, combined_text: str, domains: list[str]) -> str:
    return f"""You are summarising news coverage about "{cluster_entity}" from these publishers: {", ".join(domains)}.

ARTICLES:
{combined_text}

INSTRUCTIONS:
- Read all sources carefully
- The headline must name the specific event, person, or development — not a generic topic label
- Bad headline: "India News Updates" | Good headline: "Supreme Court Seeks Delhi Police Response on Bail Plea"
- Bad headline: "Iran Situation" | Good headline: "US and Iran Sign Framework Ceasefire Deal"
- The summary must state WHO did WHAT, WHERE, and WHY it matters
- Bullets must be specific facts with numbers, names, or outcomes — not vague statements
- If sources cover genuinely different events (not the same story), set contradiction_flag true

Reply with a valid JSON object exactly matching this schema:
{{
  "headline": "Specific factual headline naming the event, under 12 words",
  "summary": "Sentence 1: WHO did WHAT and WHERE. Sentence 2: WHY it matters or what happens next.",
  "bullets": [
    "Specific fact with a name, number, or concrete detail",
    "Second specific fact",
    "Third specific fact"
  ],
  "category": "One of: World, Politics, Business, Technology, Science, Health, Sports, Entertainment, Environment, India",
  "regions": ["Country names only"],
  "sentiment": "positive / negative / neutral",
  "contradiction_flag": false,
  "contradiction_note": "Only fill if contradiction_flag is true — describe the disagreement in one sentence"
}}"""


def _parse_response(raw: str) -> dict:
    raw = raw.strip()
    if raw.startswith("```"):
        parts = raw.split("```")
        raw = parts[1] if len(parts) > 1 else raw
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())


def _call_groq(prompt: str) -> dict:
    key = os.getenv("GROQ_API_KEY", "")
    if not key:
        raise ValueError("GROQ_API_KEY not set")

    response = requests.post(
        GROQ_API_URL,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type":  "application/json",
        },
        json={
            "model": GROQ_MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": prompt},
            ],
            "temperature":     0.2,
            "max_tokens":      600,
            "response_format": {"type": "json_object"},
        },
        timeout=30,
    )
    response.raise_for_status()
    raw = response.json()["choices"][0]["message"]["content"]
    return _parse_response(raw)


def _call_gemini(prompt: str) -> dict:
    key = os.getenv("GEMINI_API_KEY", "")
    if not key:
        raise ValueError("GEMINI_API_KEY not set")

    response = requests.post(
        GEMINI_API_URL,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type":  "application/json",
        },
        json={
            "model": GEMINI_MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": prompt},
            ],
            "temperature":     0.2,
            "max_tokens":      600,
            "response_format": {"type": "json_object"},
        },
        timeout=30,
    )
    response.raise_for_status()
    raw = response.json()["choices"][0]["message"]["content"]
    return _parse_response(raw)


def _fallback_summary(entity: str) -> dict:
    return {
        "headline":           f"Developing: {entity}",
        "summary":            "Summary unavailable at this time.",
        "bullets":            ["Story is developing", "Check sources for details", "Updates expected"],
        "category":           "World",
        "regions":            [],
        "sentiment":          "neutral",
        "contradiction_flag": False,
        "contradiction_note": "",
    }


def summarise_cluster(cluster_entity: str, combined_text: str, domains: list[str]) -> dict:
    prompt = _build_prompt(cluster_entity, combined_text, domains)

    # Primary: Groq
    try:
        result = _call_groq(prompt)
        logger.info(f"[Groq]   {cluster_entity} → {result.get('headline','')[:55]}")
        return result
    except requests.HTTPError as e:
        if e.response is not None and e.response.status_code == 429:
            logger.warning(f"Groq rate limited for '{cluster_entity}' — trying Gemini")
        else:
            logger.warning(f"Groq HTTP error for '{cluster_entity}': {e} — trying Gemini")
    except Exception as e:
        logger.warning(f"Groq failed for '{cluster_entity}': {e} — trying Gemini")

    time.sleep(1.0)

    # Fallback: Gemini
    try:
        result = _call_gemini(prompt)
        logger.info(f"[Gemini] {cluster_entity} → {result.get('headline','')[:55]}")
        return result
    except Exception as e:
        logger.warning(f"Gemini also failed for '{cluster_entity}': {e}")

    logger.warning(f"Both providers failed for '{cluster_entity}' — using fallback stub")
    return _fallback_summary(cluster_entity)