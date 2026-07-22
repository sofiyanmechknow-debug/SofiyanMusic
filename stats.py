"""/stats command — global bot statistics (owner/sudo only for full detail)."""

import platform
import time

import psutil
from pyrogram import Client, filters
from pyrogram.types import Message

from database.groups import total_chats_count
from database.stats import get_total_plays
from database.users import total_users_count
from helpers.decorators import catch_errors

_START_TIME = time.time()


@Client.on_message(filters.command("stats"))
@catch_errors
async def stats_command(client: Client, message: Message):
    users = await total_users_count()
    chats = await total_chats_count()
    plays = await get_total_plays()

    uptime_seconds = int(time.time() - _START_TIME)
    h, rem = divmod(uptime_seconds, 3600)
    m, s = divmod(rem, 60)

    cpu = psutil.cpu_percent(interval=0.3)
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    text = (
        "📊 **Sofiyan Music — Stats**\n\n"
        f"👤 Users: `{users}`\n"
        f"👥 Chats: `{chats}`\n"
        f"🎶 Total plays: `{plays}`\n\n"
        f"⏱ Uptime: `{h}h {m}m {s}s`\n"
        f"🖥 CPU usage: `{cpu}%`\n"
        f"💾 RAM usage: `{ram.percent}%` ({round(ram.used / 1024**3, 1)}GB / {round(ram.total / 1024**3, 1)}GB)\n"
        f"💽 Disk usage: `{disk.percent}%`\n"
        f"🐍 Python: `{platform.python_version()}`\n"
    )
    await message.reply_text(text)
