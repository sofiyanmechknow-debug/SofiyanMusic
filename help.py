from pyrogram import Client, filters
from pyrogram.types import CallbackQuery, Message

import config
from helpers.decorators import catch_errors
from helpers.inline import close_markup, help_markup, start_markup

HELP_CATEGORIES = {
    "help_music": (
        "🎵 **Music Commands**\n\n"
        "/play <name|link> — Play a song by name or link\n"
        "/vplay <name|link> — Play video in the voice chat\n"
        "/song <name> — Download a track as an audio file\n"
        "/video <name> — Download a track as a video file\n"
        "/lyrics <name> — Fetch lyrics for a song\n"
        "/pause — Pause playback\n"
        "/resume — Resume playback\n"
        "/skip [n] — Skip current track (or to position n)\n"
        "/stop, /end — Stop playback and clear the queue\n"
        "/seek <seconds> — Seek to a position in the current track\n"
        "/replay — Replay the current track from the start\n"
    ),
    "help_queue": (
        "📃 **Queue Commands**\n\n"
        "/queue — Show the current queue\n"
        "/current — Show the currently playing track\n"
        "/shuffle — Shuffle the upcoming queue\n"
        "/loop <n> — Loop the current track n times (0 to disable)\n"
        "/playlist — Manage your saved playlists\n"
    ),
    "help_admin": (
        "👮 **Admin Commands**\n\n"
        "/auth <reply|id> — Authorize a user to control playback\n"
        "/unauth <reply|id> — Remove authorization\n"
        "/authusers — List authorized users\n"
        "/247 <on|off> — Toggle 24/7 voice chat mode\n"
        "/volume <0-200> — Set playback volume\n"
        "/mute, /unmute — Mute/unmute the assistant in VC\n"
        "/restartstream — Restart the current stream\n"
        "/gban, /ungban — Global ban/unban a user (owner only)\n"
        "/broadcast, /pbroadcast — Broadcast a message to all chats (owner only)\n"
        "/restart — Restart the bot (owner only)\n"
        "/update — Pull latest code and restart (owner only)\n"
    ),
    "help_settings": (
        "⚙️ **Settings Commands**\n\n"
        "/settings — Open the settings panel for this chat\n"
        "/stats — Show bot statistics\n"
        "/ping — Check bot latency and uptime\n"
    ),
}


@Client.on_message(filters.command("help"))
@catch_errors
async def help_command(client: Client, message: Message):
    text = f"📖 **{config.BOT_NAME} Help**\n\nChoose a category below to see the related commands."
    await message.reply_text(text, reply_markup=help_markup())


@Client.on_callback_query(filters.regex(r"^help_menu$"))
async def help_menu_cb(client: Client, callback: CallbackQuery):
    await callback.message.edit_text(
        f"📖 **{config.BOT_NAME} Help**\n\nChoose a category below to see the related commands.",
        reply_markup=help_markup(),
    )


@Client.on_callback_query(filters.regex(r"^start_menu$"))
async def start_menu_cb(client: Client, callback: CallbackQuery):
    user = callback.from_user
    text = (
        f"👋 **Hey {user.mention}!**\n\n"
        f"I'm **{config.BOT_NAME}** — a fast, feature-rich voice chat music bot."
    )
    await callback.message.edit_text(text, reply_markup=start_markup())


@Client.on_callback_query(filters.regex(r"^help_(music|admin|queue|settings)$"))
async def help_category_cb(client: Client, callback: CallbackQuery):
    text = HELP_CATEGORIES.get(callback.data, "No info available.")
    await callback.message.edit_text(text, reply_markup=help_markup())


@Client.on_callback_query(filters.regex(r"^close$"))
async def close_cb(client: Client, callback: CallbackQuery):
    await callback.message.delete()


@Client.on_callback_query(filters.regex(r"^noop$"))
async def noop_cb(client: Client, callback: CallbackQuery):
    await callback.answer()
