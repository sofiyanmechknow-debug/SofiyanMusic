"""Admin & voice-chat management commands: 24/7 mode, volume, mute/unmute,
restart stream, global ban, and chat blacklist/whitelist.
"""

from pyrogram import Client, filters
from pyrogram.types import Message

from core.clients import calls
from database.groups import blacklist_chat, whitelist_chat
from database.settings import set_247, set_volume
from database.users import gban_user, is_gbanned, ungban_user
from helpers.decorators import catch_errors
from helpers.filters import admin_or_auth_filter, owner_filter, sudo_filter
from helpers.queue import queue_manager


@Client.on_message(filters.command("247") & filters.group & admin_or_auth_filter)
@catch_errors
async def toggle_247_command(client: Client, message: Message):
    args = message.command[1:]
    if not args or args[0].lower() not in ("on", "off"):
        await message.reply_text("❓ Usage: `/247 on` or `/247 off`")
        return
    enabled = args[0].lower() == "on"
    await set_247(message.chat.id, enabled)
    await message.reply_text(f"♾ 24/7 mode {'enabled' if enabled else 'disabled'}.")


@Client.on_message(filters.command("volume") & filters.group & admin_or_auth_filter)
@catch_errors
async def volume_command(client: Client, message: Message):
    args = message.command[1:]
    if not args or not args[0].isdigit():
        await message.reply_text("❓ Usage: `/volume <0-200>`")
        return
    volume = int(args[0])
    chat_id = message.chat.id
    if queue_manager.is_empty(chat_id):
        await message.reply_text("❌ Nothing is playing right now.")
        return
    try:
        await calls.set_volume(chat_id, volume)
        await set_volume(chat_id, volume)
        await message.reply_text(f"🔊 Volume set to `{volume}%`.")
    except Exception as e:
        await message.reply_text(f"❌ Failed to set volume: `{e}`")


@Client.on_message(filters.command("mute") & filters.group & admin_or_auth_filter)
@catch_errors
async def mute_command(client: Client, message: Message):
    try:
        await calls.mute(message.chat.id)
        await message.reply_text("🔇 Muted.")
    except Exception as e:
        await message.reply_text(f"❌ Failed to mute: `{e}`")


@Client.on_message(filters.command("unmute") & filters.group & admin_or_auth_filter)
@catch_errors
async def unmute_command(client: Client, message: Message):
    try:
        await calls.unmute(message.chat.id)
        await message.reply_text("🔊 Unmuted.")
    except Exception as e:
        await message.reply_text(f"❌ Failed to unmute: `{e}`")


@Client.on_message(filters.command("restartstream") & filters.group & admin_or_auth_filter)
@catch_errors
async def restart_stream_command(client: Client, message: Message):
    chat_id = message.chat.id
    track = queue_manager.current(chat_id)
    if not track:
        await message.reply_text("❌ Nothing is currently playing.")
        return
    try:
        await calls.change_stream(chat_id, track.stream_url)
        await message.reply_text(f"🔄 Restarted stream: **{track.title}**")
    except Exception as e:
        await message.reply_text(f"❌ Failed to restart stream: `{e}`")


# --- Owner-only: global ban ---

@Client.on_message(filters.command("gban") & owner_filter)
@catch_errors
async def gban_command(client: Client, message: Message):
    if not message.reply_to_message or not message.reply_to_message.from_user:
        await message.reply_text("❓ Reply to the user's message with `/gban <reason>`.")
        return
    target = message.reply_to_message.from_user
    reason = message.text.split(None, 1)[1] if len(message.command) > 1 else "No reason given"
    await gban_user(target.id, reason)
    await message.reply_text(f"🔨 Globally banned {target.mention}.\nReason: {reason}")


@Client.on_message(filters.command("ungban") & owner_filter)
@catch_errors
async def ungban_command(client: Client, message: Message):
    if not message.reply_to_message or not message.reply_to_message.from_user:
        await message.reply_text("❓ Reply to the user's message with `/ungban`.")
        return
    target = message.reply_to_message.from_user
    await ungban_user(target.id)
    await message.reply_text(f"✅ Removed global ban for {target.mention}.")


# --- Owner-only: chat blacklist ---

@Client.on_message(filters.command("blacklistchat") & owner_filter)
@catch_errors
async def blacklist_chat_command(client: Client, message: Message):
    args = message.command[1:]
    if not args or not args[0].lstrip("-").isdigit():
        await message.reply_text("❓ Usage: `/blacklistchat <chat_id> [reason]`")
        return
    chat_id = int(args[0])
    reason = " ".join(args[1:]) or "No reason given"
    await blacklist_chat(chat_id, reason)
    await message.reply_text(f"🚫 Blacklisted chat `{chat_id}`.")


@Client.on_message(filters.command("whitelistchat") & owner_filter)
@catch_errors
async def whitelist_chat_command(client: Client, message: Message):
    args = message.command[1:]
    if not args or not args[0].lstrip("-").isdigit():
        await message.reply_text("❓ Usage: `/whitelistchat <chat_id>`")
        return
    chat_id = int(args[0])
    await whitelist_chat(chat_id)
    await message.reply_text(f"✅ Whitelisted chat `{chat_id}`.")
