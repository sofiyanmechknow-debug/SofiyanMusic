"""YouTube search & download via yt-dlp. This is the core audio source for the bot —
every other platform helper (Spotify, Apple Music, etc.) resolves a track's metadata
and then hands the title/artist to this module to actually fetch playable audio.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

import yt_dlp

import config
from helpers.cache import cache_path, is_cached
from helpers.logger import get_logger

logger = get_logger("youtube")

_YDL_SEARCH_OPTS = {
    "quiet": True,
    "no_warnings": True,
    "extract_flat": "in_playlist",
    "default_search": "ytsearch5",
    "noplaylist": True,
    "skip_download": True,
}

_YDL_DOWNLOAD_OPTS_BASE = {
    "quiet": True,
    "no_warnings": True,
    "format": "bestaudio[ext=m4a]/bestaudio/best",
    "noplaylist": True,
    "geo_bypass": True,
    "nocheckcertificate": True,
    "postprocessors": [
        {
            "key": "FFmpegExtractAudio",
            "preferredcodec": "m4a",
            "preferredquality": "320",
        }
    ],
}


@dataclass
class SearchResult:
    title: str
    url: str            # canonical watch URL
    duration: int        # seconds
    thumbnail: str
    channel: str
    video_id: str


def _sync_search(query: str, limit: int = 5) -> list[SearchResult]:
    opts = dict(_YDL_SEARCH_OPTS)
    opts["default_search"] = f"ytsearch{limit}"
    results = []
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(query, download=False)
        entries = info.get("entries", []) if info else []
        for e in entries:
            if not e:
                continue
            vid = e.get("id", "")
            results.append(
                SearchResult(
                    title=e.get("title", "Unknown"),
                    url=f"https://www.youtube.com/watch?v={vid}",
                    duration=int(e.get("duration") or 0),
                    thumbnail=e.get("thumbnail") or (e.get("thumbnails") or [{}])[-1].get("url", ""),
                    channel=e.get("channel") or e.get("uploader") or "Unknown",
                    video_id=vid,
                )
            )
    return results


async def search(query: str, limit: int = 5) -> list[SearchResult]:
    loop = asyncio.get_event_loop()
    try:
        return await loop.run_in_executor(None, _sync_search, query, limit)
    except Exception as e:
        logger.error("YouTube search failed for %r: %s", query, e)
        return []


def _sync_download(url: str, video: bool = False) -> tuple[str, dict]:
    ext = "mp4" if video else "m4a"
    out_path = cache_path(url, ext)

    opts = dict(_YDL_DOWNLOAD_OPTS_BASE)
    if video:
        opts["format"] = "best[ext=mp4]/bestvideo[ext=mp4]+bestaudio[ext=m4a]/best"
        opts.pop("postprocessors", None)
    opts["outtmpl"] = out_path.rsplit(".", 1)[0] + ".%(ext)s"

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        # yt-dlp may append its own extension; normalize to expected out_path
        downloaded = ydl.prepare_filename(info)
        if not video:
            downloaded = downloaded.rsplit(".", 1)[0] + ".m4a"
        return downloaded, info


async def download(url: str, video: bool = False) -> tuple[str, dict]:
    """Downloads (or returns cached copy of) a track. Returns (file_path, info_dict)."""
    ext = "mp4" if video else "m4a"
    cached = is_cached(url, ext)
    if cached:
        logger.info("Cache hit for %s", url)
        return cached, {}

    loop = asyncio.get_event_loop()
    try:
        path, info = await loop.run_in_executor(None, _sync_download, url, video)
        return path, info
    except Exception as e:
        logger.error("Download failed for %s: %s", url, e)
        raise


async def get_track_info(url: str) -> SearchResult | None:
    """Fetch metadata only (no download) for a direct YouTube link."""
    loop = asyncio.get_event_loop()

    def _extract():
        opts = {"quiet": True, "no_warnings": True, "noplaylist": True, "skip_download": True}
        with yt_dlp.YoutubeDL(opts) as ydl:
            return ydl.extract_info(url, download=False)

    try:
        info = await loop.run_in_executor(None, _extract)
        if not info:
            return None
        return SearchResult(
            title=info.get("title", "Unknown"),
            url=url,
            duration=int(info.get("duration") or 0),
            thumbnail=info.get("thumbnail", ""),
            channel=info.get("channel") or info.get("uploader") or "Unknown",
            video_id=info.get("id", ""),
        )
    except Exception as e:
        logger.error("Failed to fetch info for %s: %s", url, e)
        return None


def is_duration_allowed(duration_seconds: int) -> bool:
    if config.DURATION_LIMIT_MIN <= 0:
        return True
    return duration_seconds <= config.DURATION_LIMIT_MIN * 60


def is_youtube_url(text: str) -> bool:
    return any(d in text for d in ("youtube.com/watch", "youtu.be/", "youtube.com/shorts"))
