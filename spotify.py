"""Multi-platform link resolution: Spotify, Apple Music, Deezer, JioSaavn, SoundCloud.

IMPORTANT — how this actually works:
None of these platforms offer a free, legal way to fetch playable audio streams
through their public APIs. What real bots do (and what this module does) is:
  1. Pull the track's title + artist metadata from the platform (via its public
     API where one exists, e.g. Spotify's Web API with client-credentials auth).
  2. Search YouTube for that title/artist and stream the best match through
     yt-dlp, same as a normal /play.

For SoundCloud, yt-dlp itself has a native extractor, so those links are passed
straight through without needing metadata resolution.
"""

from __future__ import annotations

import base64
import re
import time
from dataclasses import dataclass

import aiohttp

import config
from helpers.logger import get_logger

logger = get_logger("spotify")

_spotify_token: str | None = None
_spotify_token_expiry: float = 0.0


@dataclass
class ResolvedTrack:
    title: str
    artist: str
    query: str          # what to feed into YouTube search
    source: str          # spotify | apple_music | deezer | jiosaavn | soundcloud


async def _get_spotify_token() -> str | None:
    global _spotify_token, _spotify_token_expiry
    if not config.SPOTIFY_CLIENT_ID or not config.SPOTIFY_CLIENT_SECRET:
        return None
    if _spotify_token and time.time() < _spotify_token_expiry:
        return _spotify_token

    auth = base64.b64encode(
        f"{config.SPOTIFY_CLIENT_ID}:{config.SPOTIFY_CLIENT_SECRET}".encode()
    ).decode()
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://accounts.spotify.com/api/token",
            headers={"Authorization": f"Basic {auth}"},
            data={"grant_type": "client_credentials"},
        ) as resp:
            if resp.status != 200:
                logger.warning("Spotify auth failed: %s", await resp.text())
                return None
            data = await resp.json()
            _spotify_token = data["access_token"]
            _spotify_token_expiry = time.time() + data.get("expires_in", 3600) - 30
            return _spotify_token


async def resolve_spotify(url: str) -> ResolvedTrack | None:
    match = re.search(r"open\.spotify\.com/track/([a-zA-Z0-9]+)", url)
    if not match:
        return None
    track_id = match.group(1)

    token = await _get_spotify_token()
    if not token:
        logger.warning("No Spotify credentials configured; cannot resolve %s", url)
        return None

    async with aiohttp.ClientSession() as session:
        async with session.get(
            f"https://api.spotify.com/v1/tracks/{track_id}",
            headers={"Authorization": f"Bearer {token}"},
        ) as resp:
            if resp.status != 200:
                return None
            data = await resp.json()
            title = data.get("name", "")
            artists = ", ".join(a["name"] for a in data.get("artists", []))
            return ResolvedTrack(
                title=title,
                artist=artists,
                query=f"{title} {artists}",
                source="spotify",
            )


async def resolve_apple_music(url: str) -> ResolvedTrack | None:
    """Scrapes the public oEmbed-style page title (no API key required)."""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers={"User-Agent": "Mozilla/5.0"}) as resp:
                if resp.status != 200:
                    return None
                html = await resp.text()
        title_match = re.search(r"<title>(.*?)</title>", html)
        if not title_match:
            return None
        raw_title = title_match.group(1).replace("on Apple Music", "").strip()
        return ResolvedTrack(title=raw_title, artist="", query=raw_title, source="apple_music")
    except Exception as e:
        logger.warning("Apple Music resolve failed: %s", e)
        return None


async def resolve_deezer(url: str) -> ResolvedTrack | None:
    match = re.search(r"deezer\.com/(?:\w+/)?track/(\d+)", url)
    if not match:
        return None
    track_id = match.group(1)
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"https://api.deezer.com/track/{track_id}") as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
                title = data.get("title", "")
                artist = data.get("artist", {}).get("name", "")
                return ResolvedTrack(
                    title=title, artist=artist, query=f"{title} {artist}", source="deezer"
                )
    except Exception as e:
        logger.warning("Deezer resolve failed: %s", e)
        return None


async def resolve_jiosaavn(url: str) -> ResolvedTrack | None:
    """JioSaavn has no official public API; fall back to page-title scraping."""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers={"User-Agent": "Mozilla/5.0"}) as resp:
                if resp.status != 200:
                    return None
                html = await resp.text()
        title_match = re.search(r"<title>(.*?)</title>", html)
        if not title_match:
            return None
        raw_title = title_match.group(1).split("|")[0].strip()
        return ResolvedTrack(title=raw_title, artist="", query=raw_title, source="jiosaavn")
    except Exception as e:
        logger.warning("JioSaavn resolve failed: %s", e)
        return None


def is_soundcloud_url(url: str) -> bool:
    return "soundcloud.com" in url


def detect_platform(url: str) -> str | None:
    if "open.spotify.com/track" in url:
        return "spotify"
    if "music.apple.com" in url:
        return "apple_music"
    if "deezer.com" in url:
        return "deezer"
    if "jiosaavn.com" in url:
        return "jiosaavn"
    if "soundcloud.com" in url:
        return "soundcloud"
    return None


async def resolve(url: str) -> ResolvedTrack | None:
    platform = detect_platform(url)
    if platform == "spotify":
        return await resolve_spotify(url)
    if platform == "apple_music":
        return await resolve_apple_music(url)
    if platform == "deezer":
        return await resolve_deezer(url)
    if platform == "jiosaavn":
        return await resolve_jiosaavn(url)
    return None
