from datasketch import MinHash, MinHashLSH

from logger_config import get_logger

logger = get_logger(__name__)

_lsh = MinHashLSH(threshold=0.85, num_perm=64)
_inserted: set[str] = set()


def _make_minhash(text: str) -> MinHash:
    m = MinHash(num_perm=64)
    words = text.lower().split()
    for i in range(max(1, len(words) - 2)):
        shingle = " ".join(words[i:i + 3])
        m.update(shingle.encode())
    return m


def is_duplicate(text: str, article_id: str) -> bool:
    if len(text.split()) < 50:
        return False
    m = _make_minhash(text)
    try:
        if _lsh.query(m):
            return True
        if article_id not in _inserted:
            _lsh.insert(article_id, m)
            _inserted.add(article_id)
        return False
    except Exception:
        return False
