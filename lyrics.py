"""/lyrics command.

Uses the free, keyless lyrics.ovh API by default. If a Genius API token is
configured (GENIUS_API_TOKEN), it's used as a richer fallback since Genius
has much better coverage — but Genius's API returns a webpage URL rather than
plain lyrics text (their ToS doesn't allow scraping lyrics text via API), so
in that case we link out instead of embedding the text.
"""

import aiohttp
from pyrogram import Client, filters
from pyrogram.types import Message

import config
from helpers.decorators import catch_errors

LYRICS_OVH_API = "https://api.lyrics.ovh/v1/{artist}/{title}"
GENIUS_SEARCH_API = "https://api.genius.com/search"


async def _search_lyrics_ovh(query: str) -> str | None:
    parts = query.split(" ", 1)
    if len(parts) < 2:
        artist, title = "", parts[0]
    else:
        artist, title = parts[0], parts[1]

    async with aiohttp.ClientSession() as session:
        async with session.get(LYRICS_OVH_API.format(artist=artist, title=title)) as resp:
            if resp.status != 200:
                return None
            data = await resp.json()
            return data.get("lyrics")


async def _search_genius(query: str) -> tuple[str, str] | None:
    if not config.GENIUS_API_TOKEN:
        return None
    async with aiohttp.ClientSession() as session:
        async with session.get(
            GENIUS_SEARCH_API,
            headers={"Authorization": f"Bearer {config.GENIUS_API_TOKEN}"},
            params={"q": query},
        ) as resp:
            if resp.status != 200:
                return None
            data = await resp.json()
            hits = data.get("response", {}).get("hits", [])
            if not hits:
                return None
            song = hits[0]["result"]
            return song.get("full_title", query), song.get("url", "")


@Client.on_message(filters.command("lyrics"))
@catch_errors
async def lyrics_command(client: Client, message: Message):
    if len(message.command) < 2:
        await message.reply_text("❓ Usage: `/lyrics <song name>`")
        return

    query = message.text.split(None, 1)[1].strip()
    status = await message.reply_text(f"🔎 Searching lyrics for `{query}`...")

    lyrics = await _search_lyrics_ovh(query)
    if lyrics:
        text = lyrics.strip()
        if len(text) > 3800:
            text = text[:3800] + "\n\n…(truncated)"
        await status.edit_text(f"🎤 **Lyrics — {query}**\n\n{text}")
        return

    genius_result = await _search_genius(query)
    if genius_result:
        title, url = genius_result
        await status.edit_text(f"🎤 Couldn't embed lyrics directly, but found **{title}** on Genius:\n{url}")
        return

    await status.edit_text(f"❌ No lyrics found for `{query}`.")
