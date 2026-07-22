"""Voice-chat lifecycle helpers: auto-leave-when-empty timers and 24/7 persistence."""

from __future__ import annotations

import asyncio

import config
from database.settings import is_247
from helpers.logger import get_logger
from helpers.queue import queue_manager

logger = get_logger("voice")

# chat_id -> asyncio.Task
_auto_leave_tasks: dict[int, asyncio.Task] = {}


def cancel_auto_leave(chat_id: int) -> None:
    task = _auto_leave_tasks.pop(chat_id, None)
    if task and not task.done():
        task.cancel()


def schedule_auto_leave(chat_id: int, leave_callback) -> None:
    """Schedules the assistant to leave the VC after config.AUTO_LEAVE_SECONDS
    of an empty queue, unless 24/7 mode is enabled for that chat.
    """
    cancel_auto_leave(chat_id)

    async def _watch():
        try:
            await asyncio.sleep(config.AUTO_LEAVE_SECONDS)
            if not queue_manager.is_empty(chat_id):
                return
            if await is_247(chat_id):
                return
            logger.info("Auto-leaving empty VC in chat %s", chat_id)
            await leave_callback(chat_id)
        except asyncio.CancelledError:
            pass

    _auto_leave_tasks[chat_id] = asyncio.create_task(_watch())
