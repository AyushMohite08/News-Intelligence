import re

from datasketch import MinHash, MinHashLSH

from core.logging import get_logger

logger = get_logger(__name__)

MIN_WORDS = 50
NUM_PERM = 128
SIMILARITY_THRESHOLD = 0.80

_lsh = MinHashLSH(threshold=SIMILARITY_THRESHOLD, num_perm=NUM_PERM)
_inserted: set[str] = set()


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _make_minhash(text: str) -> MinHash:
    minhash = MinHash(num_perm=NUM_PERM)
    words = _tokenize(text)
    shingles = [" ".join(words[index:index + 3]) for index in range(max(1, len(words) - 2))]
    for shingle in shingles:
        minhash.update(shingle.encode("utf-8"))
    return minhash


def is_duplicate(text: str, article_id: str) -> bool:
    if len(_tokenize(text)) < MIN_WORDS:
        return False

    minhash = _make_minhash(text)
    try:
        if _lsh.query(minhash):
            return True
        if article_id not in _inserted:
            _lsh.insert(article_id, minhash)
            _inserted.add(article_id)
        return False
    except Exception as exc:
        logger.warning("MinHash dedup failed for %s: %s", article_id, exc)
        return False
