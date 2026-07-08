# summariser/summariser.py
import os
import json
import time
import requests
from dotenv import load_dotenv
from logger_config import get_logger
from summariser.model_pool import call_pool

load_dotenv()
logger = get_logger(__name__)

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

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user",   "content": prompt},
    ]

    raw = call_pool(messages, max_tokens=600)

    if raw is None:
        logger.warning(f"All models failed for '{cluster_entity}' — using fallback")
        return _fallback_summary(cluster_entity)

    try:
        return _parse_response(raw)
    except Exception as e:
        logger.warning(f"JSON parse failed for '{cluster_entity}': {e}")
        return _fallback_summary(cluster_entity)