"""Owner-only broadcast commands: /broadcast and /pbroadcast (pinned)."""

import asyncio

from pyrogram import Client, filters
from pyrogram.errors import FloodWait
from pyrogram.types import Message

from database.groups import get_all_chats
from database.users import get_all_users
from helpers.decorators import catch_errors
from helpers.filters import owner_filter


async def _do_broadcast(client: Client, message: Message, text: str, pin: bool, target_chats: bool, target_users: bool):
    sent, failed = 0, 0

    targets = []
    if target_chats:
        targets += [c["chat_id"] for c in await get_all_chats()]
    if target_users:
        targets += [u["user_id"] for u in await get_all_users()]

    status = await message.reply_text(f"📢 Broadcasting to {len(targets)} chat(s)...")

    for target_id in targets:
        try:
            sent_msg = await client.send_message(target_id, text)
            if pin:
                try:
                    await sent_msg.pin(disable_notification=True)
                except Exception:
                    pass
            sent += 1
        except FloodWait as e:
            await asyncio.sleep(e.value)
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)  # gentle throttle to avoid hitting flood limits

    await status.edit_text(f"✅ Broadcast complete.\nSent: `{sent}` | Failed: `{failed}`")


@Client.on_message(filters.command("broadcast") & owner_filter)
@catch_errors
async def broadcast_command(client: Client, message: Message):
    if len(message.command) < 2 and not message.reply_to_message:
        await message.reply_text("❓ Usage: `/broadcast <message>` (or reply to a message).")
        return
    text = message.text.split(None, 1)[1] if len(message.command) > 1 else message.reply_to_message.text
    await _do_broadcast(client, message, text, pin=False, target_chats=True, target_users=True)


@Client.on_message(filters.command("pbroadcast") & owner_filter)
@catch_errors
async def pinned_broadcast_command(client: Client, message: Message):
    if len(message.command) < 2 and not message.reply_to_message:
        await message.reply_text("❓ Usage: `/pbroadcast <message>` (or reply to a message).")
        return
    text = message.text.split(None, 1)[1] if len(message.command) > 1 else message.reply_to_message.text
    await _do_broadcast(client, message, text, pin=True, target_chats=True, target_users=False)
