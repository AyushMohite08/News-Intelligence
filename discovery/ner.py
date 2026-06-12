from collections import Counter
from functools import lru_cache

import spacy

VALID_TYPES = {
    "PERSON",
    "ORG",
    "GPE",
    "EVENT",
    "PRODUCT",
    "NORP",
    "FAC",
    "LOC",
}

ENTITY_BLOCKLIST = {
    "United States",
    "America",
    "Washington",
    "White House",
    "Europe",
    "Asia",
    "Middle East",
    "West",
    "East",
    "Reuters",
    "BBC",
    "CNN",
    "Associated Press",
    "AFP",
    "Twitter",
    "Facebook",
    "Google",
    "Microsoft",
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
    "Tab",
    "Hormuz",
    "Strait",
    "Fiserv",
}

VERB_TOKENS = {
    "launches",
    "launch",
    "regulate",
    "announces",
    "announce",
    "says",
    "said",
    "calls",
    "warns",
    "urges",
    "seeks",
    "hits",
    "rises",
    "falls",
    "drops",
    "gains",
    "wins",
    "loses",
    "faces",
    "passes",
    "bans",
    "signs",
    "approves",
    "rejects",
    "suspends",
    "halts",
    "resumes",
    "begins",
    "ends",
    "opens",
    "closes",
    "confirms",
    "denies",
    "reveals",
    "reports",
    "demands",
}


@lru_cache(maxsize=1)
def get_nlp():
    return spacy.load("en_core_web_sm")


def _is_clean(entity) -> bool:
    if len(entity) >= 3:
        return False

    if entity.label_ == "NORP" and len(entity) == 1:
        return False

    token_texts = {token.text.lower() for token in entity}
    if token_texts & VERB_TOKENS:
        return False

    return True


def extract_entities(titles: list[str], min_count: int = 1) -> Counter:
    counts = Counter()
    clean_titles = [title for title in titles if title and isinstance(title, str)]
    if not clean_titles:
        return counts

    docs = list(
        get_nlp().pipe(
            clean_titles,
            batch_size=64,
            disable=["parser", "lemmatizer"],
        )
    )

    for doc in docs:
        for entity in doc.ents:
            if entity.label_ not in VALID_TYPES:
                continue
            if not _is_clean(entity):
                continue

            text = entity.text.strip()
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
    return Counter({entity: count for entity, count in counts.items() if count >= min_count})
