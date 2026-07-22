"""Owner-only /restart and /update commands."""

import os
import subprocess
import sys

from pyrogram import Client, filters
from pyrogram.types import Message

from helpers.decorators import catch_errors
from helpers.filters import owner_filter
from helpers.logger import get_logger

logger = get_logger("restart")


@Client.on_message(filters.command("restart") & owner_filter)
@catch_errors
async def restart_command(client: Client, message: Message):
    await message.reply_text("🔄 Restarting...")
    logger.info("Restart requested by owner.")
    os.execl(sys.executable, sys.executable, "bot.py")


@Client.on_message(filters.command("update") & owner_filter)
@catch_errors
async def update_command(client: Client, message: Message):
    status = await message.reply_text("⬇️ Pulling latest changes from git...")
    try:
        result = subprocess.run(
            ["git", "pull"], capture_output=True, text=True, timeout=60
        )
        output = (result.stdout + result.stderr).strip() or "No output."
    except FileNotFoundError:
        await status.edit_text("❌ Git is not installed on this system.")
        return
    except subprocess.TimeoutExpired:
        await status.edit_text("❌ `git pull` timed out.")
        return

    if "Already up to date" in output:
        await status.edit_text(f"✅ Already up to date.\n\n```{output}```")
        return

    await status.edit_text(f"✅ Updated. Restarting...\n\n```{output[-1500:]}```")
    logger.info("Update pulled by owner, restarting.")
    os.execl(sys.executable, sys.executable, "bot.py")
