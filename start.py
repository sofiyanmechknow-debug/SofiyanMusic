from pyrogram import Client, filters
from pyrogram.types import Message

import config
from database.groups import add_chat
from database.users import add_user
from helpers.decorators import catch_errors
from helpers.inline import start_markup


@Client.on_message(filters.command("start") & filters.private)
@catch_errors
async def start_private(client: Client, message: Message):
    user = message.from_user
    await add_user(user.id, user.first_name or "", user.username)

    text = (
        f"👋 **Hey {user.mention}!**\n\n"
        f"I'm **{config.BOT_NAME}** — a fast, feature-rich voice chat music bot.\n\n"
        "Add me to your group and use /play to get started, or tap **Help** below "
        "to see everything I can do."
    )
    await message.reply_text(text, reply_markup=start_markup())


@Client.on_message(filters.command("start") & filters.group)
@catch_errors
async def start_group(client: Client, message: Message):
    await add_chat(message.chat.id, message.chat.title or "")
    if message.from_user:
        await add_user(message.from_user.id, message.from_user.first_name or "", message.from_user.username)
    await message.reply_text(
        f"🎵 **{config.BOT_NAME}** is up and running here.\n\nUse /play <song name> to start playing music in the voice chat."
    )
