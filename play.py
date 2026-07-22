"""Core /play and /vplay commands."""

from pyrogram import Client, filters
from pyrogram.types import Message

from core.clients import calls
from helpers.decorators import catch_errors, rate_limit
from helpers.filters import play_permission_filter
from helpers.inline import player_markup
from helpers.queue import queue_manager
from helpers.stream import ResolveError, prepare_track
from helpers.voice import cancel_auto_leave


def _format_duration(seconds: int) -> str:
    if not seconds:
        return "Live/Unknown"
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    return f"{h:d}:{m:02d}:{s:02d}" if h else f"{m:d}:{s:02d}"


async def _handle_play(client: Client, message: Message, video: bool):
    if message.chat.type.name not in ("GROUP", "SUPERGROUP"):
        await message.reply_text("🚫 This command only works in groups with an active voice chat.")
        return

    query = None
    if len(message.command) > 1:
        query = message.text.split(None, 1)[1].strip()
    elif message.reply_to_message and message.reply_to_message.audio:
        query = message.reply_to_message.audio.file_name or message.reply_to_message.audio.title
    elif message.reply_to_message and message.reply_to_message.text:
        query = message.reply_to_message.text.strip()

    if not query:
        await message.reply_text(
            "❓ Please give me a song name or link.\n\n__Example:__ `/play alan walker faded`"
        )
        return

    status = await message.reply_text(f"🔎 Searching for `{query}`...")
    chat_id = message.chat.id
    requester = message.from_user.id if message.from_user else 0

    was_empty = queue_manager.is_empty(chat_id)

    try:
        track = await prepare_track(chat_id, requester, query, video=video)
    except ResolveError as e:
        await status.edit_text(f"❌ {e}")
        return
    except Exception as e:
        await status.edit_text(f"❌ Failed to fetch that track: `{e}`")
        return

    cancel_auto_leave(chat_id)

    if was_empty:
        try:
            await calls.join_and_play(chat_id, track.stream_url, video=video)
        except Exception as e:
            await status.edit_text(
                f"❌ Couldn't join the voice chat: `{e}`\n\n"
                "Make sure a voice chat is active and the assistant account has permission to join it."
            )
            return
        await status.edit_text(
            f"▶️ **Now playing:** [{track.title}]({track.url})\n"
            f"⏱ Duration: `{_format_duration(track.duration)}`\n"
            f"🙋 Requested by: {message.from_user.mention if message.from_user else 'Unknown'}",
            reply_markup=player_markup(),
            disable_web_page_preview=True,
        )
    else:
        position = len(queue_manager.get(chat_id).tracks) - 1
        await status.edit_text(
            f"📥 **Added to queue at position #{position}:**\n[{track.title}]({track.url})\n"
            f"⏱ Duration: `{_format_duration(track.duration)}`",
            disable_web_page_preview=True,
        )


@Client.on_message(filters.command("play") & filters.group & play_permission_filter)
@catch_errors
@rate_limit
async def play_command(client: Client, message: Message):
    await _handle_play(client, message, video=False)


@Client.on_message(filters.command("vplay") & filters.group & play_permission_filter)
@catch_errors
@rate_limit
async def vplay_command(client: Client, message: Message):
    await _handle_play(client, message, video=True)
