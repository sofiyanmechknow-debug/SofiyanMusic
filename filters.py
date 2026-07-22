"""Custom Pyrogram filters used across plugins."""

from pyrogram import filters
from pyrogram.types import Message

import config
from database.groups import is_auth_user
from database.settings import get_setting


async def _owner_filter(_, __, message: Message) -> bool:
    user = message.from_user
    return bool(user and user.id == config.OWNER_ID)


async def _sudo_filter(_, __, message: Message) -> bool:
    user = message.from_user
    if not user:
        return False
    return user.id == config.OWNER_ID or user.id in config.SUDO_USERS


async def _admin_or_auth_filter(_, __, message: Message) -> bool:
    """True if the sender is a chat admin, a bot sudo user, or explicitly authorized."""
    user = message.from_user
    if not user:
        # Anonymous admins send messages on behalf of the chat itself.
        return message.sender_chat is not None
    if user.id == config.OWNER_ID or user.id in config.SUDO_USERS:
        return True
    if await is_auth_user(message.chat.id, user.id):
        return True
    try:
        member = await message._client.get_chat_member(message.chat.id, user.id)
        return member.status in ("administrator", "creator")
    except Exception:
        return False


async def _play_permission_filter(_, __, message: Message) -> bool:
    """Respects the chat's configured play_mode (everyone / admin-only)."""
    mode = await get_setting(message.chat.id, "play_mode")
    if mode == "everyone":
        return True
    return await _admin_or_auth_filter(_, __, message)


owner_filter = filters.create(_owner_filter)
sudo_filter = filters.create(_sudo_filter)
admin_or_auth_filter = filters.create(_admin_or_auth_filter)
play_permission_filter = filters.create(_play_permission_filter)
