"""/skip command — skips the current track, or jumps to a given queue position."""

from pyrogram import Client, filters
from pyrogram.types import Message

from core.clients import calls
from helpers.decorators import catch_errors
from helpers.filters import admin_or_auth_filter
from helpers.queue import queue_manager


@Client.on_message(filters.command("skip") & filters.group & admin_or_auth_filter)
@catch_errors
async def skip_command(client: Client, message: Message):
    chat_id = message.chat.id
    if queue_manager.is_empty(chat_id):
        await message.reply_text("❌ The queue is empty.")
        return

    args = message.command[1:]
    if args and args[0].isdigit():
        index = int(args[0])
        next_track = queue_manager.skip_to(chat_id, index)
        if next_track is None:
            await message.reply_text("❌ Invalid queue position.")
            return
    else:
        next_track = queue_manager.next_track(chat_id)

    if next_track is None:
        await calls.leave(chat_id)
        await message.reply_text("⏭ Skipped. Queue is now empty — leaving the voice chat.")
        return

    try:
        await calls.change_stream(chat_id, next_track.stream_url)
    except Exception as e:
        await message.reply_text(f"❌ Failed to play next track: `{e}`")
        return

    await message.reply_text(f"⏭ **Skipped.** Now playing: [{next_track.title}]({next_track.url})", disable_web_page_preview=True)
