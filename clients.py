"""Shared Pyrogram client instances.

Two clients are used, which is standard for Telegram VC music bots:
  - `app`       : the actual bot account (@SofiyanMusicBot), handles commands/UI.
  - `assistant` : a regular user account (logged in via STRING_SESSION) that
                  physically joins the voice chat, since bot accounts cannot
                  join Telegram group calls.
"""

from pyrogram import Client

import config
from core.call import SofiyanCalls

app = Client(
    name="SofiyanMusicBot",
    api_id=config.API_ID,
    api_hash=config.API_HASH,
    bot_token=config.BOT_TOKEN,
    plugins=dict(root="plugins"),
    sleep_threshold=30,
)

assistant = Client(
    name="SofiyanAssistant",
    api_id=config.API_ID,
    api_hash=config.API_HASH,
    session_string=config.STRING_SESSION,
    sleep_threshold=30,
    no_updates=False,
)

# Shared voice-chat streaming controller, used by every plugin that touches playback.
calls = SofiyanCalls(assistant)
