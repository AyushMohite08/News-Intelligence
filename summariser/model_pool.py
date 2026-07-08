import os
import time
import requests
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv
from logger_config import get_logger

load_dotenv()
logger = get_logger(__name__)

GROQ_URL   = "https://api.groq.com/openai/v1/chat/completions"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"


@dataclass
class Model:
    name:        str
    provider:    str          # "groq" or "gemini"
    model_id:    str
    rpm_limit:   int          # requests per minute
    rpd_limit:   int          # requests per day
    # Runtime counters
    rpm_used:    int   = 0
    rpd_used:    int   = 0
    rpm_window:  float = field(default_factory=time.time)
    daily_reset: float = field(default_factory=time.time)
    backoff_until: float = 0.0

    def is_available(self) -> bool:
        now = time.time()
        # Hard skip if in backoff
        if now < self.backoff_until:
            return False
        # Reset RPM counter every 60 seconds
        if now - self.rpm_window >= 60:
            self.rpm_used   = 0
            self.rpm_window = now
        # Reset daily counter every 24 hours
        if now - self.daily_reset >= 86400:
            self.rpd_used   = 0
            self.daily_reset = now
        # Check limits — leave 20% buffer to avoid hitting the edge
        rpm_ok = self.rpm_used < int(self.rpm_limit * 0.8)
        rpd_ok = self.rpd_used < int(self.rpd_limit * 0.95)
        return rpm_ok and rpd_ok

    def headroom(self) -> float:
        """Score: higher = more capacity available. Used for selection."""
        if not self.is_available():
            return -1.0
        now = time.time()
        if now - self.rpm_window >= 60:
            self.rpm_used   = 0
            self.rpm_window = now
        rpm_ratio = 1.0 - (self.rpm_used / self.rpm_limit)
        rpd_ratio = 1.0 - (self.rpd_used / self.rpd_limit)
        return min(rpm_ratio, rpd_ratio)

    def record_call(self):
        self.rpm_used += 1
        self.rpd_used += 1

    def set_backoff(self, seconds: float):
        self.backoff_until = time.time() + seconds
        logger.info(f"  [{self.name}] backing off for {seconds:.0f}s")


# ── Pool definition ────────────────────────────────────────────────────────
# All 6 models you tested. Ordered by quality preference within each tier.

_POOL: list[Model] = [
    # Groq — fast inference
    Model("groq-llama70b",   "groq",   "llama-3.3-70b-versatile",              rpm_limit=30,  rpd_limit=1000),
    Model("groq-llama4",     "groq",   "meta-llama/llama-4-scout-17b-16e-instruct", rpm_limit=30, rpd_limit=1000),
    Model("groq-llama8b",    "groq",   "llama-3.1-8b-instant",                 rpm_limit=30,  rpd_limit=14400),
    Model("groq-allam",      "groq",   "allam-2-7b",                           rpm_limit=30,  rpd_limit=7000),
    # Gemini — fallback
    Model("gemini-flash31",  "gemini", "gemini-3.1-flash-lite",                rpm_limit=15,  rpd_limit=500),
    Model("gemini-flash25",  "gemini", "gemini-2.5-flash-lite",                rpm_limit=10,  rpd_limit=20),
]

_GROQ_KEY   = os.getenv("GROQ_API_KEY",   "")
_GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")


def _pick_model() -> Optional[Model]:
    """Pick model with highest headroom. Returns None if all exhausted."""
    candidates = [(m.headroom(), m) for m in _POOL]
    candidates.sort(key=lambda x: x[0], reverse=True)
    best_score, best_model = candidates[0]
    if best_score < 0:
        return None
    return best_model


def _call_model(model: Model, messages: list[dict], max_tokens: int) -> str:
    """Make one API call to a specific model. Returns raw response text."""
    key = _GROQ_KEY if model.provider == "groq" else _GEMINI_KEY
    url = GROQ_URL   if model.provider == "groq" else GEMINI_URL

    resp = requests.post(
        url,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={
            "model":           model.model_id,
            "messages":        messages,
            "temperature":     0.1,
            "max_tokens":      max_tokens,
            "response_format": {"type": "json_object"},
        },
        timeout=30,
    )

    if resp.status_code == 429:
        # Read retry-after header if present, else default 15s
        retry_after = float(resp.headers.get("retry-after", 15))
        model.set_backoff(retry_after)
        raise requests.HTTPError("429", response=resp)

    resp.raise_for_status()
    model.record_call()
    return resp.json()["choices"][0]["message"]["content"]


def call_pool(
    messages:   list[dict],
    max_tokens: int = 600,
    max_retries: int = 3,
) -> Optional[str]:
    """
    Call the best available model. Retries up to max_retries times
    using different models if needed. Returns None if all fail.
    """
    for attempt in range(max_retries):
        model = _pick_model()

        if model is None:
            # All models exhausted — find shortest backoff and wait
            soonest = min(_POOL, key=lambda m: m.backoff_until)
            wait = max(0.0, soonest.backoff_until - time.time())
            if wait > 0:
                logger.info(f"All models in backoff — waiting {wait:.1f}s for {soonest.name}")
                time.sleep(wait + 0.5)
                soonest.backoff_until = 0.0
            continue

        try:
            result = _call_model(model, messages, max_tokens)
            logger.debug(f"  [{model.name}] success (rpm={model.rpm_used}/{model.rpm_limit})")
            return result
        except requests.HTTPError as e:
            status = e.response.status_code if e.response is not None else 0
            if status == 429:
                logger.info(f"  [{model.name}] 429 — switching model")
                continue   # model already backed off, pick again
            logger.warning(f"  [{model.name}] HTTP {status} — skipping")
            model.set_backoff(5.0)
            continue
        except Exception as e:
            logger.warning(f"  [{model.name}] error: {e} — skipping")
            model.set_backoff(5.0)
            continue

    logger.warning("All retries exhausted across model pool")
    return None