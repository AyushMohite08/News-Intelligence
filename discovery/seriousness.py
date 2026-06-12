# discovery/seriousness.py
import re
from logger_config import get_logger

logger = get_logger(__name__)

# ==================== FILLER PATTERNS (Hard Reject - Highest Priority) ====================
FILLER_PATTERNS = [
    # Numbered listicles
    r"^\d+\s+(things|ways|reasons|tips|tricks|facts|signs|steps|ideas|secrets|habits)",
    # "How to" guides
    r"\bhow to\b",
    # Opinion / commentary / analysis (FIXED: no trailing \b after colon)
    r"\bopinion:",
    r"\bopinion\b",
    r"\bopinion piece\b",
    r"\bcommentary:",
    r"\banalysis:",
    # Evergreen guides & "everything you need"
    r"\beverything you need to know\b",
    r"\bhere('s| is) what\b",
    r"\bwhy you should\b",
    r"\bthe (best|worst|top|ultimate|complete|only|real|true)\b.{0,40}\b(guide|list|way|tips|secret|tricks|methods)",
    r"\bthis (one|simple|little|single)\b.{0,30}\b(thing|tip|trick|way|secret)",
    r"\bwill (blow your mind|shock you|surprise you|change your life|transform)",
    r"\byou (won't believe|need to|should|must|have to)",
    # Media & sponsored
    r"\bwatch:",
    r"\bsponsored\b",
    r"\badvertisement\b",
    r"\bpodcast:\b",
    r"\bvideo:\b",
    r"\bphoto(s|gallery)?:\b",
    # Weekly digests
    r"\bweekly (roundup|recap|digest|newsletter|briefing)\b",
    r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday) (reads|links|briefing|digest)\b",
    # Q&A
    r"\bask me anything\b",
    r"\bama\b",
]

# ==================== SERIOUS SIGNALS (Positive Accept) ====================
SERIOUS_SIGNALS = [
    r"\b(killed|dead|died|death|deaths|casualties|injured)\b",
    r"\b(arrested|detained|charged|indicted|convicted|sentenced)\b",
    r"\b(elected|appointed|resigned|fired|ousted|stepped down)\b",
    r"\b(launched|deployed|attacked|struck|bombed|invaded|withdrew)\b",
    r"\b(signed|passed|approved|rejected|vetoed|enacted|banned)\b",
    r"\b(announced|confirmed|revealed|admitted|denied|declared)\b",
    r"\b(earthquake|flood|cyclone|hurricane|tornado|tsunami|wildfire)\b",
    r"\b(crash|explosion|collapse|outbreak|epidemic|pandemic)\b",
    r"\b(merger|acquisition|ipo|bankruptcy|default|bailout)\b",
    r"\b(rate hike|rate cut|gdp|inflation|recession|surplus|deficit)\b",
    r"\b(ceasefire|sanctions|treaty|agreement|deal|accord)\b",
    r"\b(summit|g7|g20|un|nato|who|wto|imf|world bank)\b",
    r"\b(court|supreme court|verdict|ruling|judgment|appeal)\b",
    r"\b(election|referendum|vote|ballot|poll|results)\b",
    r"\b(million|billion|trillion)\b.{0,25}\b(dollars|rupees|euros|pounds|crore|lakh)\b",
]

_filler_re = re.compile("|".join(FILLER_PATTERNS), re.IGNORECASE)
_serious_re = re.compile("|".join(SERIOUS_SIGNALS), re.IGNORECASE)


def is_serious(title: str) -> bool:
    """
    Production-grade news title filter.
    Strict order: 1. Hard reject filler → 2. Positive serious signal → 3. Clean headline heuristic.
    """
    if not title or len(title.strip()) < 15:
        logger.debug(f"Rejected (too short): '{title}'")
        return False

    title_clean = title.strip()

    # 1. HARD REJECT: Any filler pattern match (now correctly catches "Opinion:")
    if _filler_re.search(title_clean):
        logger.debug(f"Filtered as filler: '{title_clean}'")
        return False

    # 2. POSITIVE ACCEPT: Clear serious news signal
    if _serious_re.search(title_clean):
        logger.debug(f"Accepted as serious (signal match): '{title_clean}'")
        return True

    # 3. HEURISTIC: Require an action verb in a plausible headline length window.
    word_count = len(title_clean.split())
    lower_title = title_clean.lower()
    tokens = set(lower_title.split())
    action_verbs = [
        "says", "announces", "reports", "reveals", "hits", "strikes",
        "raises", "cuts", "approves", "rejects", "agrees", "launches",
        "passes", "bans", "warns", "urges", "calls", "seeks", "faces",
        "wins", "loses", "drops", "rises", "falls", "opens", "closes",
        "suspends", "halts", "resumes", "extends", "ends", "begins",
        "testifies", "vows", "plans",
    ]
    has_action = any(verb in tokens for verb in action_verbs)

    if 6 <= word_count <= 22 and has_action:
        logger.debug(f"Accepted as serious (heuristic + action verb): '{title_clean}'")
        return True

    logger.debug(f"Rejected as ambiguous/evergreen: '{title_clean}'")
    return False


def filter_serious(titles: list[str]) -> list[str]:
    """Batch filter with summary logging."""
    if not titles:
        logger.info("Seriousness filter: empty input")
        return []

    filtered = [t for t in titles if is_serious(t)]
    logger.info(f"Seriousness filter: {len(titles)} titles → {len(filtered)} serious titles kept")
    return filtered


def is_serious_hn(title: str) -> bool:
    """
    Lighter filter specifically for Hacker News titles.
    """
    if not title or len(title.strip()) < 10:
        return False

    title_clean = title.strip()

    if _filler_re.search(title_clean):
        return False

    if title_clean.startswith(("Ask HN", "Show HN", "Tell HN")):
        return False

    return True