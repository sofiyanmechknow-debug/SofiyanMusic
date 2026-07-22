"""Local disk cache for downloaded audio/video, keyed by a stable hash of the source URL.

Keeping already-downloaded tracks avoids re-downloading/re-encoding the same
song every time it's requested, which is the single biggest performance win
for a VC music bot.
"""

import hashlib
import os
import time

import config

os.makedirs(config.CACHE_DIR, exist_ok=True)

# Evict cached files older than this many seconds (default 7 days)
MAX_CACHE_AGE_SECONDS = 7 * 24 * 60 * 60


def _key_for(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()


def cache_path(url: str, ext: str = "m4a") -> str:
    return os.path.join(config.CACHE_DIR, f"{_key_for(url)}.{ext}")


def is_cached(url: str, ext: str = "m4a") -> str | None:
    path = cache_path(url, ext)
    return path if os.path.exists(path) and os.path.getsize(path) > 0 else None


def cleanup_cache() -> int:
    """Removes stale cache files. Returns number of files removed."""
    removed = 0
    now = time.time()
    for fname in os.listdir(config.CACHE_DIR):
        fpath = os.path.join(config.CACHE_DIR, fname)
        try:
            if os.path.isfile(fpath) and now - os.path.getmtime(fpath) > MAX_CACHE_AGE_SECONDS:
                os.remove(fpath)
                removed += 1
        except OSError:
            continue
    return removed


def cache_size_bytes() -> int:
    total = 0
    for fname in os.listdir(config.CACHE_DIR):
        fpath = os.path.join(config.CACHE_DIR, fname)
        if os.path.isfile(fpath):
            total += os.path.getsize(fpath)
    return total
