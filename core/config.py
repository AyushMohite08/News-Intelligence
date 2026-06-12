import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    base_dir: Path
    log_dir: Path
    redis_url: str
    discovery_ttl_seconds: int = 20 * 60
    article_ttl_seconds: int = 6 * 60 * 60
    summary_ttl_seconds: int = 6 * 60 * 60


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        base_dir=BASE_DIR,
        log_dir=BASE_DIR / "logs",
        redis_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    )
