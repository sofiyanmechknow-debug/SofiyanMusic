"""/settings command and its inline callbacks."""

from pyrogram import Client, filters
from pyrogram.types import CallbackQuery, Message

from database.settings import get_settings, update_setting
from helpers.decorators import catch_errors
from helpers.filters import admin_or_auth_filter
from helpers.inline import settings_markup


@Client.on_message(filters.command("settings") & filters.group & admin_or_auth_filter)
@catch_errors
async def settings_command(client: Client, message: Message):
    chat_id = message.chat.id
    settings = await get_settings(chat_id)
    await message.reply_text(
        f"⚙️ **Settings for {message.chat.title}**\n\nTap an option below to change it.",
        reply_markup=settings_markup(chat_id, settings["play_mode"], settings["247_mode"]),
    )


@Client.on_callback_query(filters.regex(r"^settings_menu$"))
async def settings_menu_cb(client: Client, callback: CallbackQuery):
    chat_id = callback.message.chat.id
    settings = await get_settings(chat_id)
    await callback.message.edit_text(
        f"⚙️ **Settings**\n\nTap an option below to change it.",
        reply_markup=settings_markup(chat_id, settings["play_mode"], settings["247_mode"]),
    )


@Client.on_callback_query(filters.regex(r"^toggle_playmode_(-?\d+)$"))
async def toggle_playmode_cb(client: Client, callback: CallbackQuery):
    chat_id = int(callback.data.split("_")[-1])
    settings = await get_settings(chat_id)
    new_mode = "admin" if settings["play_mode"] == "everyone" else "everyone"
    await update_setting(chat_id, "play_mode", new_mode)
    await callback.answer(f"Play mode set to: {new_mode}")
    settings = await get_settings(chat_id)
    await callback.message.edit_reply_markup(settings_markup(chat_id, settings["play_mode"], settings["247_mode"]))


@Client.on_callback_query(filters.regex(r"^toggle_247_(-?\d+)$"))
async def toggle_247_cb(client: Client, callback: CallbackQuery):
    chat_id = int(callback.data.split("_")[-1])
    settings = await get_settings(chat_id)
    new_val = not settings["247_mode"]
    await update_setting(chat_id, "247_mode", new_val)
    await callback.answer(f"24/7 mode: {'ON' if new_val else 'OFF'}")
    settings = await get_settings(chat_id)
    await callback.message.edit_reply_markup(settings_markup(chat_id, settings["play_mode"], settings["247_mode"]))
