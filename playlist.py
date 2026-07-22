"""Playlist management (/playlist) plus standalone download commands /song and /video."""

from pyrogram import Client, filters
from pyrogram.types import Message

from database.playlist import (
    add_track_to_playlist,
    create_playlist,
    delete_playlist,
    get_playlist,
    get_user_playlists,
    remove_track_from_playlist,
)
from helpers.decorators import catch_errors
from helpers.stream import ResolveError, resolve_query
from helpers.youtube import download, is_duration_allowed


HELP_TEXT = (
    "🎼 **Playlist Commands**\n\n"
    "`/playlist create <name>` — create a new playlist\n"
    "`/playlist delete <name>` — delete a playlist\n"
    "`/playlist add <name> | <song name or link>` — add a track\n"
    "`/playlist remove <name> <index>` — remove a track by its number\n"
    "`/playlist show <name>` — view a playlist's tracks\n"
    "`/playlist list` — list all your playlists\n"
)


@Client.on_message(filters.command("playlist"))
@catch_errors
async def playlist_command(client: Client, message: Message):
    args = message.command[1:]
    user_id = message.from_user.id if message.from_user else 0

    if not args:
        await message.reply_text(HELP_TEXT)
        return

    action = args[0].lower()

    if action == "list":
        playlists = await get_user_playlists(user_id)
        if not playlists:
            await message.reply_text("📭 You don't have any playlists yet.")
            return
        lines = "\n".join(f"• **{p['name']}** ({len(p['tracks'])} tracks)" for p in playlists)
        await message.reply_text(f"🎼 **Your playlists:**\n\n{lines}")
        return

    if action == "create":
        if len(args) < 2:
            await message.reply_text("❓ Usage: `/playlist create <name>`")
            return
        name = " ".join(args[1:])
        ok = await create_playlist(user_id, name)
        await message.reply_text(f"✅ Created playlist **{name}**." if ok else "❌ You already have a playlist with that name.")
        return

    if action == "delete":
        if len(args) < 2:
            await message.reply_text("❓ Usage: `/playlist delete <name>`")
            return
        name = " ".join(args[1:])
        ok = await delete_playlist(user_id, name)
        await message.reply_text(f"🗑 Deleted playlist **{name}**." if ok else "❌ Playlist not found.")
        return

    if action == "show":
        if len(args) < 2:
            await message.reply_text("❓ Usage: `/playlist show <name>`")
            return
        name = " ".join(args[1:])
        playlist = await get_playlist(user_id, name)
        if not playlist:
            await message.reply_text("❌ Playlist not found.")
            return
        if not playlist["tracks"]:
            await message.reply_text(f"📭 **{name}** is empty.")
            return
        lines = "\n".join(f"`{i}.` [{t['title']}]({t['url']})" for i, t in enumerate(playlist["tracks"]))
        await message.reply_text(f"🎼 **{name}**\n\n{lines}", disable_web_page_preview=True)
        return

    if action == "add":
        rest = " ".join(args[1:])
        if "|" not in rest:
            await message.reply_text("❓ Usage: `/playlist add <name> | <song name or link>`")
            return
        name, query = [p.strip() for p in rest.split("|", 1)]
        status = await message.reply_text(f"🔎 Resolving `{query}`...")
        try:
            result = await resolve_query(query)
        except ResolveError as e:
            await status.edit_text(f"❌ {e}")
            return
        ok = await add_track_to_playlist(user_id, name, result.title, result.url)
        if ok:
            await status.edit_text(f"✅ Added **{result.title}** to **{name}**.")
        else:
            await status.edit_text("❌ Playlist not found. Create it first with `/playlist create <name>`.")
        return

    if action == "remove":
        if len(args) < 3 or not args[-1].isdigit():
            await message.reply_text("❓ Usage: `/playlist remove <name> <index>`")
            return
        index = int(args[-1])
        name = " ".join(args[1:-1])
        ok = await remove_track_from_playlist(user_id, name, index)
        await message.reply_text("✅ Track removed." if ok else "❌ Invalid playlist or index.")
        return

    await message.reply_text(HELP_TEXT)


@Client.on_message(filters.command("song"))
@catch_errors
async def song_command(client: Client, message: Message):
    if len(message.command) < 2:
        await message.reply_text("❓ Usage: `/song <song name or link>`")
        return
    query = message.text.split(None, 1)[1].strip()
    status = await message.reply_text(f"🔎 Fetching `{query}`...")
    try:
        result = await resolve_query(query)
        if not is_duration_allowed(result.duration):
            await status.edit_text("❌ That track is too long to download.")
            return
        path, _ = await download(result.url, video=False)
    except ResolveError as e:
        await status.edit_text(f"❌ {e}")
        return
    except Exception as e:
        await status.edit_text(f"❌ Download failed: `{e}`")
        return

    await status.edit_text("📤 Uploading...")
    await message.reply_audio(path, title=result.title, performer=result.channel, caption=f"🎵 {result.title}")
    await status.delete()


@Client.on_message(filters.command("video"))
@catch_errors
async def video_command(client: Client, message: Message):
    if len(message.command) < 2:
        await message.reply_text("❓ Usage: `/video <song name or link>`")
        return
    query = message.text.split(None, 1)[1].strip()
    status = await message.reply_text(f"🔎 Fetching `{query}`...")
    try:
        result = await resolve_query(query)
        if not is_duration_allowed(result.duration):
            await status.edit_text("❌ That video is too long to download.")
            return
        path, _ = await download(result.url, video=True)
    except ResolveError as e:
        await status.edit_text(f"❌ {e}")
        return
    except Exception as e:
        await status.edit_text(f"❌ Download failed: `{e}`")
        return

    await status.edit_text("📤 Uploading...")
    await message.reply_video(path, caption=f"🎬 {result.title}")
    await status.delete()
