"""/stop and /end commands — stop playback, clear queue, and leave the voice chat."""

from pyrogram import Client, filters
from pyrogram.types import Message

from core.clients import calls
from helpers.decorators import catch_errors
from helpers.filters import admin_or_auth_filter
from helpers.queue import queue_manager


@Client.on_message(filters.command(["stop", "end"]) & filters.group & admin_or_auth_filter)
@catch_errors
async def stop_command(client: Client, message: Message):
    chat_id = message.chat.id
    queue_manager.clear(chat_id)
    await calls.leave(chat_id)
    await message.reply_text("⏹ Playback stopped, queue cleared, and I've left the voice chat.")
