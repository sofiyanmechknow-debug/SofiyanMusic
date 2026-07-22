"""/ping command."""

import time

import psutil
from pyrogram import Client, filters
from pyrogram.types import Message

from helpers.decorators import catch_errors

_START_TIME = time.time()


@Client.on_message(filters.command("ping"))
@catch_errors
async def ping_command(client: Client, message: Message):
    start = time.monotonic()
    status = await message.reply_text("🏓 Pinging...")
    latency_ms = (time.monotonic() - start) * 1000

    uptime_seconds = int(time.time() - _START_TIME)
    h, rem = divmod(uptime_seconds, 3600)
    m, s = divmod(rem, 60)

    cpu = psutil.cpu_percent(interval=0.3)
    ram = psutil.virtual_memory().percent

    await status.edit_text(
        f"🏓 **Pong!** `{latency_ms:.2f} ms`\n\n"
        f"⏱ Uptime: `{h}h {m}m {s}s`\n"
        f"🖥 CPU: `{cpu}%`\n"
        f"💾 RAM: `{ram}%`"
    )
