# discovery/ner.py
import spacy
from collections import Counter

# Load once at module level — don't reload on every call
_nlp = spacy.load("en_core_web_sm")

# Entity types we care about for news topic discovery
VALID_TYPES = {
    "PERSON", "ORG", "GPE", "EVENT", "PRODUCT", "NORP", "FAC", "LOC",
}

# Entities that pass spaCy but are still useless as topic seeds
ENTITY_BLOCKLIST = {
    # Too generic even when correctly identified as GPE/ORG
    "United States", "America", "Washington", "White House",
    "Europe", "Asia", "Middle East", "West", "East",
    # Common orgs that appear in every story
    "Reuters", "BBC", "CNN", "Associated Press", "AFP",
    "Twitter", "Facebook", "Google", "Microsoft",
    # Temporal / generic
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
    "Saturday", "Sunday", "January", "February", "March",
    "April", "May", "June", "July", "August", "September",
    "October", "November", "December", "Tab", "Hormuz", "Strait", "Fiserv",
}

# Verb-like tokens that signal a fragment, not an entity name
_VERB_TOKENS = {
    "launches", "launch", "regulate", "announces", "announce",
    "says", "said", "calls", "warns", "urges", "seeks", "hits",
    "rises", "falls", "drops", "gains", "wins", "loses", "faces",
    "passes", "bans", "signs", "approves", "rejects", "suspends",
    "halts", "resumes", "begins", "ends", "opens", "closes",
    "confirms", "denies", "reveals", "reports", "demands",
}


def _is_clean(ent) -> bool:
    """Three-filter post-processor on top of spaCy NER."""

    # Filter 1 — drop 3+ token entities (phrase fragments)
    if len(ent) >= 3:
        return False

    # Filter 2 — drop single-token NORP (Republican, Democrat, Iranian)
    if ent.label_ == "NORP" and len(ent) == 1:
        return False

    # Filter 3 — drop any entity containing a verb-like token
    token_texts = {t.text.lower() for t in ent}
    if token_texts & _VERB_TOKENS:
        return False

    return True


def extract_entities(titles: list[str], min_count: int = 1) -> Counter:
    counts = Counter()

    # Process all titles in one batch — much faster than one-by-one
    docs = list(_nlp.pipe(
        [t for t in titles if t and isinstance(t, str)],
        batch_size=64,
        disable=["parser", "lemmatizer"],  # only need NER
    ))

    for doc in docs:
        for ent in doc.ents:
            if ent.label_ not in VALID_TYPES:
                continue
            if not _is_clean(ent):
                continue

            text = ent.text.strip()

            if len(text) < 3:
                continue
            if text in ENTITY_BLOCKLIST:
                continue
            if text.isupper() and len(text) <= 4:
                continue
            if text[0].isdigit():
                continue

            counts[text] += 1

    if min_count <= 1:
        return counts
    return Counter({e: c for e, c in counts.items() if c >= min_count})
