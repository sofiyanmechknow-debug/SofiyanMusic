"""Reusable decorators: rate limiting, error catching, auth checks."""

import functools
import time
import traceback
from collections import defaultdict

from pyrogram import Client
from pyrogram.types import Message

import config
from helpers.logger import get_logger

logger = get_logger("decorators")

# chat_id -> list[timestamps]
_flood_tracker: dict[int, list[float]] = defaultdict(list)


def rate_limit(func):
    """Simple sliding-window flood control per chat."""

    @functools.wraps(func)
    async def wrapper(client: Client, message: Message, *args, **kwargs):
        chat_id = message.chat.id
        now = time.monotonic()
        window = _flood_tracker[chat_id]
        window[:] = [t for t in window if now - t < config.FLOOD_WINDOW_SECONDS]

        if len(window) >= config.FLOOD_MAX_CALLS:
            await message.reply_text(
                "⚠️ You're sending commands too fast. Please slow down."
            )
            return
        window.append(now)
        return await func(client, message, *args, **kwargs)

    return wrapper


def catch_errors(func):
    """Log exceptions from a handler instead of letting Pyrogram swallow them silently."""

    @functools.wraps(func)
    async def wrapper(client: Client, message: Message, *args, **kwargs):
        try:
            return await func(client, message, *args, **kwargs)
        except Exception as e:
            logger.error("Error in handler %s: %s\n%s", func.__name__, e, traceback.format_exc())
            try:
                await message.reply_text(f"❌ An error occurred: `{e}`")
            except Exception:
                pass
            if config.LOGGER_ID:
                try:
                    await client.send_message(
                        config.LOGGER_ID,
                        f"⚠️ **Exception in `{func.__name__}`**\n\n`{e}`\n\n```{traceback.format_exc()[-3000:]}```",
                    )
                except Exception:
                    pass

    return wrapper
