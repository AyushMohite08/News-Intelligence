import re

from core.logging import get_logger

logger = get_logger(__name__)

FILLER_PATTERNS = [
    r"^\d+\s+(things|ways|reasons|tips|tricks|facts|signs|steps|ideas|secrets|habits)",
    r"\bhow to\b",
    r"\bopinion:",
    r"\bopinion\b",
    r"\bopinion piece\b",
    r"\bcommentary:",
    r"\banalysis:",
    r"\beverything you need to know\b",
    r"\bhere('s| is) what\b",
    r"\bwhy you should\b",
    r"\bthe (best|worst|top|ultimate|complete|only|real|true)\b.{0,40}\b(guide|list|way|tips|secret|tricks|methods)",
    r"\bthis (one|simple|little|single)\b.{0,30}\b(thing|tip|trick|way|secret)",
    r"\bwill (blow your mind|shock you|surprise you|change your life|transform)",
    r"\byou (won't believe|need to|should|must|have to)",
    r"\bwatch:",
    r"\bsponsored\b",
    r"\badvertisement\b",
    r"\bpodcast:\b",
    r"\bvideo:\b",
    r"\bphoto(s|gallery)?:\b",
    r"\bweekly (roundup|recap|digest|newsletter|briefing)\b",
    r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday) (reads|links|briefing|digest)\b",
    r"\bask me anything\b",
    r"\bama\b",
]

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

FILLER_RE = re.compile("|".join(FILLER_PATTERNS), re.IGNORECASE)
SERIOUS_RE = re.compile("|".join(SERIOUS_SIGNALS), re.IGNORECASE)

ACTION_VERBS = {
    "says",
    "announces",
    "reports",
    "reveals",
    "hits",
    "strikes",
    "raises",
    "cuts",
    "approves",
    "rejects",
    "agrees",
    "launches",
    "passes",
    "bans",
    "warns",
    "urges",
    "calls",
    "seeks",
    "faces",
    "wins",
    "loses",
    "drops",
    "rises",
    "falls",
    "opens",
    "closes",
    "suspends",
    "halts",
    "resumes",
    "extends",
    "ends",
    "begins",
    "testifies",
    "vows",
    "plans",
}


def is_serious(title: str) -> bool:
    if not title or len(title.strip()) < 15:
        logger.debug("Rejected (too short): %r", title)
        return False

    title_clean = title.strip()
    if FILLER_RE.search(title_clean):
        logger.debug("Filtered as filler: %r", title_clean)
        return False

    if SERIOUS_RE.search(title_clean):
        logger.debug("Accepted as serious (signal match): %r", title_clean)
        return True

    word_count = len(title_clean.split())
    tokens = set(title_clean.lower().split())
    has_action = any(verb in tokens for verb in ACTION_VERBS)

    if 6 <= word_count <= 22 and has_action:
        logger.debug("Accepted as serious (heuristic + action verb): %r", title_clean)
        return True

    logger.debug("Rejected as ambiguous/evergreen: %r", title_clean)
    return False


def filter_serious(titles: list[str]) -> list[str]:
    if not titles:
        logger.info("Seriousness filter: empty input")
        return []

    filtered = [title for title in titles if is_serious(title)]
    logger.info("Seriousness filter: %s titles -> %s serious titles kept", len(titles), len(filtered))
    return filtered


def is_serious_hn(title: str) -> bool:
    if not title or len(title.strip()) < 10:
        return False

    title_clean = title.strip()
    if FILLER_RE.search(title_clean):
        return False

    return not title_clean.startswith(("Ask HN", "Show HN", "Tell HN"))
