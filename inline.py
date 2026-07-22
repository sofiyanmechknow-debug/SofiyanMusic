"""Inline keyboard builders for a consistent, modern dark-themed UI."""

from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

import config


def start_markup() -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton("➕ Add me to your group", url=f"https://t.me/{config.BOT_USERNAME}?startgroup=true"),
        ],
        [
            InlineKeyboardButton("📖 Help", callback_data="help_menu"),
            InlineKeyboardButton("⚙️ Settings", callback_data="settings_menu"),
        ],
    ]
    if config.SUPPORT_CHAT:
        rows.append([InlineKeyboardButton("💬 Support Chat", url=config.SUPPORT_CHAT)])
    if config.UPDATES_CHANNEL:
        rows.append([InlineKeyboardButton("📢 Updates", url=config.UPDATES_CHANNEL)])
    return InlineKeyboardMarkup(rows)


def help_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🎵 Music", callback_data="help_music"),
                InlineKeyboardButton("👮 Admin", callback_data="help_admin"),
            ],
            [
                InlineKeyboardButton("📃 Queue", callback_data="help_queue"),
                InlineKeyboardButton("⚙️ Settings", callback_data="help_settings"),
            ],
            [InlineKeyboardButton("⬅️ Back", callback_data="start_menu")],
        ]
    )


def close_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("✖️ Close", callback_data="close")]])


def player_markup(is_paused: bool = False) -> InlineKeyboardMarkup:
    play_pause = InlineKeyboardButton("▶️ Resume", callback_data="vc_resume") if is_paused \
        else InlineKeyboardButton("⏸ Pause", callback_data="vc_pause")
    return InlineKeyboardMarkup(
        [
            [play_pause, InlineKeyboardButton("⏭ Skip", callback_data="vc_skip")],
            [
                InlineKeyboardButton("🔁 Loop", callback_data="vc_loop"),
                InlineKeyboardButton("🔀 Shuffle", callback_data="vc_shuffle"),
            ],
            [InlineKeyboardButton("⏹ Stop", callback_data="vc_stop")],
        ]
    )


def queue_pagination_markup(page: int, total_pages: int) -> InlineKeyboardMarkup:
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"queue_page_{page - 1}"))
    nav.append(InlineKeyboardButton(f"{page + 1}/{max(total_pages, 1)}", callback_data="noop"))
    if page < total_pages - 1:
        nav.append(InlineKeyboardButton("➡️", callback_data=f"queue_page_{page + 1}"))
    return InlineKeyboardMarkup([nav, [InlineKeyboardButton("✖️ Close", callback_data="close")]])


def settings_markup(chat_id: int, mode: str, is_247: bool) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(f"🎚 Play mode: {mode}", callback_data=f"toggle_playmode_{chat_id}")],
            [InlineKeyboardButton(f"♾ 24/7 mode: {'ON' if is_247 else 'OFF'}", callback_data=f"toggle_247_{chat_id}")],
            [InlineKeyboardButton("✖️ Close", callback_data="close")],
        ]
    )


def confirm_markup(action: str, payload: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("✅ Confirm", callback_data=f"confirm_{action}_{payload}"),
                InlineKeyboardButton("❌ Cancel", callback_data="close"),
            ]
        ]
    )
