"""High-level orchestration: turn a user's /play query into a playing (or queued) track.

This is the glue between helpers.youtube / helpers.spotify (resolving *what*
to play) and helpers.queue + core.call (actually playing it).
"""

from __future__ import annotations

from dataclasses import dataclass

from database.stats import log_play
from helpers import spotify, youtube
from helpers.logger import get_logger
from helpers.queue import Track, queue_manager

logger = get_logger("stream")


@dataclass
class ResolveError(Exception):
    message: str


async def resolve_query(query: str) -> youtube.SearchResult:
    """Resolves a free-text search, a YouTube URL, or a supported platform link
    (Spotify/Apple Music/Deezer/JioSaavn/SoundCloud) down to a single YouTube
    SearchResult ready to download.
    """
    query = query.strip()

    platform = spotify.detect_platform(query)

    if platform == "soundcloud":
        # yt-dlp natively supports SoundCloud URLs, no resolution needed.
        info = await youtube.get_track_info(query)
        if not info:
            raise ResolveError("Could not fetch that SoundCloud track.")
        return info

    if platform:
        resolved = await spotify.resolve(query)
        if not resolved:
            raise ResolveError(
                f"Couldn't resolve that {platform.replace('_', ' ').title()} link. "
                "Make sure it's a valid track link."
            )
        results = await youtube.search(resolved.query, limit=1)
        if not results:
            raise ResolveError(f"No YouTube match found for '{resolved.query}'.")
        return results[0]

    if youtube.is_youtube_url(query):
        info = await youtube.get_track_info(query)
        if not info:
            raise ResolveError("Could not fetch that YouTube video. It may be private or region-locked.")
        return info

    # Plain text search
    results = await youtube.search(query, limit=1)
    if not results:
        raise ResolveError(f"No results found for '{query}'.")
    return results[0]


async def prepare_track(chat_id: int, requester_id: int, query: str, video: bool = False) -> Track:
    """Resolves + downloads a track and adds it to the chat's queue. Returns the Track."""
    result = await resolve_query(query)

    if not youtube.is_duration_allowed(result.duration):
        raise ResolveError(
            f"'{result.title}' is too long to play (limit is set by the bot owner)."
        )

    file_path, _info = await youtube.download(result.url, video=video)

    track = Track(
        title=result.title,
        url=result.url,
        stream_url=file_path,
        duration=result.duration,
        requested_by=requester_id,
        thumbnail=result.thumbnail,
        platform="youtube",
    )
    queue_manager.add(chat_id, track)
    await log_play(chat_id, requester_id, track.title, track.url)
    return track
