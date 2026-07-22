"""/pause command."""

from pyrogram import Client, filters
from pyrogram.types import Message

from core.clients import calls
from helpers.decorators import catch_errors
from helpers.filters import admin_or_auth_filter
from helpers.queue import queue_manager


@Client.on_message(filters.command("pause") & filters.group & admin_or_auth_filter)
@catch_errors
async def pause_command(client: Client, message: Message):
    chat_id = message.chat.id
    if queue_manager.is_empty(chat_id):
        await message.reply_text("❌ Nothing is currently playing.")
        return

    await calls.pause(chat_id)
    queue_manager.set_paused(chat_id, True)
    await message.reply_text("⏸ Playback paused.")
