"""Authorized-user management: /auth, /unauth, /authusers."""

from pyrogram import Client, filters
from pyrogram.types import Message

from database.groups import add_auth_user, get_auth_users, remove_auth_user
from helpers.decorators import catch_errors
from helpers.filters import admin_or_auth_filter


def _extract_target(message: Message) -> tuple[int, str] | None:
    if message.reply_to_message and message.reply_to_message.from_user:
        u = message.reply_to_message.from_user
        return u.id, u.mention
    if len(message.command) > 1 and message.command[1].isdigit():
        uid = int(message.command[1])
        return uid, str(uid)
    return None


@Client.on_message(filters.command("auth") & filters.group & admin_or_auth_filter)
@catch_errors
async def auth_command(client: Client, message: Message):
    target = _extract_target(message)
    if not target:
        await message.reply_text("❓ Reply to a user's message or use `/auth <user_id>`.")
        return
    uid, mention = target
    await add_auth_user(message.chat.id, uid)
    await message.reply_text(f"✅ {mention} is now authorized to control playback in this chat.")


@Client.on_message(filters.command("unauth") & filters.group & admin_or_auth_filter)
@catch_errors
async def unauth_command(client: Client, message: Message):
    target = _extract_target(message)
    if not target:
        await message.reply_text("❓ Reply to a user's message or use `/unauth <user_id>`.")
        return
    uid, mention = target
    await remove_auth_user(message.chat.id, uid)
    await message.reply_text(f"✅ Removed {mention}'s playback authorization.")


@Client.on_message(filters.command("authusers") & filters.group)
@catch_errors
async def authusers_command(client: Client, message: Message):
    users = await get_auth_users(message.chat.id)
    if not users:
        await message.reply_text("📭 No authorized users in this chat yet.")
        return
    lines = "\n".join(f"• `{uid}`" for uid in users)
    await message.reply_text(f"👥 **Authorized users:**\n\n{lines}")
