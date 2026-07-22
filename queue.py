"""Queue-state commands: /queue, /current, /shuffle, /loop, /seek, /replay, /remove, /clearqueue."""

import os

from pyrogram import Client, filters
from pyrogram.types import CallbackQuery, Message

from core.clients import calls
from helpers.decorators import catch_errors
from helpers.ffmpeg import seek_stream
from helpers.filters import admin_or_auth_filter
from helpers.inline import queue_pagination_markup
from helpers.queue import queue_manager

PAGE_SIZE = 10


def _format_duration(seconds: int) -> str:
    if not seconds:
        return "Live/Unknown"
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    return f"{h:d}:{m:02d}:{s:02d}" if h else f"{m:d}:{s:02d}"


def _render_queue_page(chat_id: int, page: int) -> tuple[str, int]:
    q = queue_manager.get(chat_id)
    if not q.tracks:
        return "📭 The queue is empty.", 0

    lines = [f"🎵 **Queue for this chat** ({len(q.tracks)} track(s))\n"]
    lines.append(f"▶️ **Now Playing:** [{q.tracks[0].title}]({q.tracks[0].url})\n")

    upcoming = q.tracks[1:]
    total_pages = max(1, (len(upcoming) + PAGE_SIZE - 1) // PAGE_SIZE)
    page = max(0, min(page, total_pages - 1))
    start = page * PAGE_SIZE
    chunk = upcoming[start:start + PAGE_SIZE]

    if chunk:
        lines.append("**Up next:**")
        for i, t in enumerate(chunk, start=start + 1):
            lines.append(f"`{i}.` [{t.title}]({t.url}) — `{_format_duration(t.duration)}`")
    else:
        lines.append("No more tracks queued.")

    return "\n".join(lines), total_pages


@Client.on_message(filters.command("queue") & filters.group)
@catch_errors
async def queue_command(client: Client, message: Message):
    text, total_pages = _render_queue_page(message.chat.id, 0)
    await message.reply_text(text, reply_markup=queue_pagination_markup(0, total_pages), disable_web_page_preview=True)


@Client.on_callback_query(filters.regex(r"^queue_page_(\d+)$"))
async def queue_page_cb(client: Client, callback: CallbackQuery):
    page = int(callback.data.split("_")[-1])
    text, total_pages = _render_queue_page(callback.message.chat.id, page)
    await callback.message.edit_text(text, reply_markup=queue_pagination_markup(page, total_pages), disable_web_page_preview=True)


@Client.on_message(filters.command("current") & filters.group)
@catch_errors
async def current_command(client: Client, message: Message):
    track = queue_manager.current(message.chat.id)
    if not track:
        await message.reply_text("❌ Nothing is currently playing.")
        return
    await message.reply_text(
        f"🎶 **Currently playing:** [{track.title}]({track.url})\n⏱ Duration: `{_format_duration(track.duration)}`",
        disable_web_page_preview=True,
    )


@Client.on_message(filters.command("shuffle") & filters.group & admin_or_auth_filter)
@catch_errors
async def shuffle_command(client: Client, message: Message):
    if queue_manager.is_empty(message.chat.id):
        await message.reply_text("❌ The queue is empty.")
        return
    queue_manager.shuffle(message.chat.id)
    await message.reply_text("🔀 Queue shuffled.")


@Client.on_message(filters.command("loop") & filters.group & admin_or_auth_filter)
@catch_errors
async def loop_command(client: Client, message: Message):
    args = message.command[1:]
    if not args or not args[0].isdigit():
        await message.reply_text("❓ Usage: `/loop <count>` — e.g. `/loop 3` or `/loop 0` to disable.")
        return
    count = int(args[0])
    queue_manager.set_loop(message.chat.id, count)
    if count == 0:
        await message.reply_text("🔁 Loop disabled.")
    else:
        await message.reply_text(f"🔁 Looping current track {count} more time(s).")


@Client.on_message(filters.command("seek") & filters.group & admin_or_auth_filter)
@catch_errors
async def seek_command(client: Client, message: Message):
    chat_id = message.chat.id
    track = queue_manager.current(chat_id)
    if not track:
        await message.reply_text("❌ Nothing is currently playing.")
        return

    args = message.command[1:]
    if not args or not args[0].lstrip("-").isdigit():
        await message.reply_text("❓ Usage: `/seek <seconds>`")
        return

    seconds = int(args[0])
    if seconds < 0 or (track.duration and seconds >= track.duration):
        await message.reply_text("❌ Seek position is out of range for this track.")
        return

    status = await message.reply_text(f"⏩ Seeking to `{_format_duration(seconds)}`...")
    seek_out = track.stream_url + ".seek.mp4" if track.stream_url.endswith(".mp4") else track.stream_url + ".seek.m4a"
    ok = await seek_stream(track.stream_url, seconds, seek_out)
    if not ok:
        await status.edit_text("❌ Seek failed.")
        return

    try:
        await calls.change_stream(chat_id, seek_out, video=track.stream_url.endswith(".mp4"))
        queue_manager.get(chat_id).current_position = seconds
        await status.edit_text(f"⏩ Seeked to `{_format_duration(seconds)}`.")
    except Exception as e:
        await status.edit_text(f"❌ Failed to apply seek: `{e}`")


@Client.on_message(filters.command("replay") & filters.group & admin_or_auth_filter)
@catch_errors
async def replay_command(client: Client, message: Message):
    chat_id = message.chat.id
    track = queue_manager.current(chat_id)
    if not track:
        await message.reply_text("❌ Nothing is currently playing.")
        return
    try:
        await calls.change_stream(chat_id, track.stream_url, video=track.stream_url.endswith(".mp4"))
        queue_manager.get(chat_id).current_position = 0
        await message.reply_text(f"🔁 Replaying **{track.title}** from the start.")
    except Exception as e:
        await message.reply_text(f"❌ Failed to replay: `{e}`")


@Client.on_message(filters.command("remove") & filters.group & admin_or_auth_filter)
@catch_errors
async def remove_command(client: Client, message: Message):
    args = message.command[1:]
    if not args or not args[0].isdigit():
        await message.reply_text("❓ Usage: `/remove <queue position>`")
        return
    index = int(args[0])
    removed = queue_manager.remove_at(message.chat.id, index)
    if not removed:
        await message.reply_text("❌ Invalid queue position.")
        return
    await message.reply_text(f"🗑 Removed **{removed.title}** from the queue.")


@Client.on_message(filters.command("clearqueue") & filters.group & admin_or_auth_filter)
@catch_errors
async def clear_queue_command(client: Client, message: Message):
    queue_manager.clear(message.chat.id)
    await message.reply_text("🧹 Queue cleared (current track keeps playing).")
