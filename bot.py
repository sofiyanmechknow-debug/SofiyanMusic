"""
Sofiyan Music — entrypoint.

Starts the bot client, the assistant userbot client, and PyTgCalls, then wires
up automatic queue advancement and idle-VC cleanup.
"""

import asyncio
import os
import shutil
import sys

import config
from helpers.logger import LOGGER, get_logger

logger = get_logger("bootstrap")


def check_ffmpeg() -> None:
    if shutil.which("ffmpeg") is None:
        LOGGER.error("FFmpeg is not installed or not on PATH. Install it before running the bot.")
        sys.exit(1)
    LOGGER.info("FFmpeg check passed.")


def check_ytdlp() -> None:
    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        LOGGER.error("yt-dlp is not installed. Run: pip install -r requirements.txt")
        sys.exit(1)
    LOGGER.info("yt-dlp check passed.")


def create_folders() -> None:
    for path in (config.CACHE_DIR, config.DOWNLOADS_DIR, config.LOGS_DIR):
        os.makedirs(path, exist_ok=True)
    LOGGER.info("Required folders verified/created.")


def run_migrations() -> None:
    """Placeholder for future schema migrations. MongoDB is schemaless, so this
    mainly exists as a hook for index creation and data backfills.
    """
    LOGGER.info("No pending migrations.")


async def _create_indexes() -> None:
    from database import db

    await db["users"].create_index("user_id", unique=True)
    await db["chats"].create_index("chat_id", unique=True)
    await db["auth_users"].create_index([("chat_id", 1), ("user_id", 1)], unique=True)
    await db["chat_settings"].create_index("chat_id", unique=True)
    await db["playlists"].create_index([("user_id", 1), ("name", 1)], unique=True)
    LOGGER.info("Database indexes ensured.")


async def main() -> None:
    config.validate_config()
    check_ffmpeg()
    check_ytdlp()
    create_folders()
    run_migrations()

    # Imported after env validation so a missing .env fails fast with a clean message.
    from core.clients import app, assistant, calls
    from helpers.queue import queue_manager
    from helpers.voice import schedule_auto_leave

    await _create_indexes()

    async def on_track_end(chat_id: int) -> None:
        """Called by PyTgCalls when a stream naturally finishes; advances the queue."""
        next_track = queue_manager.next_track(chat_id)
        if next_track is None:
            schedule_auto_leave(chat_id, calls.leave)
            return
        try:
            await calls.change_stream(chat_id, next_track.stream_url)
        except Exception as e:
            logger.error("Failed to auto-advance queue in %s: %s", chat_id, e)

    calls.set_track_end_callback(on_track_end)

    LOGGER.info("Starting %s ...", config.BOT_NAME)
    await assistant.start()
    await app.start()
    await calls.start()

    me = await app.get_me()
    LOGGER.info("Bot started as @%s", me.username)

    if config.LOGGER_ID:
        try:
            await app.send_message(config.LOGGER_ID, f"✅ **{config.BOT_NAME}** started successfully.")
        except Exception as e:
            logger.warning("Could not send startup message to LOGGER_ID: %s", e)

    await asyncio.Event().wait()  # run forever


if __name__ == "__main__":
    try:
        import uvloop

        uvloop.install()
    except ImportError:
        pass  # uvloop is optional and unavailable on Windows

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        LOGGER.info("Shutting down (KeyboardInterrupt).")
