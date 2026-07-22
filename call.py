"""Voice chat streaming layer built on PyTgCalls 2.x.

Wraps play/pause/resume/stop/mute/seek operations and wires up stream-end
events so the queue automatically advances to the next track.
"""

from __future__ import annotations

import asyncio

from pytgcalls import PyTgCalls
from pytgcalls.types import MediaStream, Update
from pytgcalls.exceptions import NoActiveGroupCall

import config
from helpers.logger import get_logger
from helpers.queue import queue_manager

logger = get_logger("call")


class SofiyanCalls:
    def __init__(self, assistant_client) -> None:
        self.pytgcalls = PyTgCalls(assistant_client)
        self._on_track_end_callback = None

    def set_track_end_callback(self, callback) -> None:
        """callback(chat_id: int) -> Awaitable, invoked when a stream naturally ends."""
        self._on_track_end_callback = callback

    def register_handlers(self) -> None:
        @self.pytgcalls.on_update()
        async def _handle_update(client: PyTgCalls, update: Update):
            try:
                # StreamEnded-style updates trigger auto-advance to next track
                if type(update).__name__ in ("StreamEnded", "StreamAudioEnded"):
                    chat_id = getattr(update, "chat_id", None)
                    if chat_id and self._on_track_end_callback:
                        await self._on_track_end_callback(chat_id)
            except Exception as e:
                logger.error("Error handling PyTgCalls update: %s", e)

    async def start(self) -> None:
        await self.pytgcalls.start()
        self.register_handlers()
        logger.info("PyTgCalls started.")

    async def join_and_play(self, chat_id: int, file_path: str, video: bool = False) -> None:
        stream = MediaStream(
            file_path,
            video_flags=MediaStream.Flags.AUTO_DETECT if video else MediaStream.Flags.IGNORE,
        )
        await self.pytgcalls.play(chat_id, stream)

    async def change_stream(self, chat_id: int, file_path: str, video: bool = False) -> None:
        stream = MediaStream(
            file_path,
            video_flags=MediaStream.Flags.AUTO_DETECT if video else MediaStream.Flags.IGNORE,
        )
        await self.pytgcalls.play(chat_id, stream)

    async def pause(self, chat_id: int) -> None:
        await self.pytgcalls.pause(chat_id)

    async def resume(self, chat_id: int) -> None:
        await self.pytgcalls.resume(chat_id)

    async def leave(self, chat_id: int) -> None:
        try:
            await self.pytgcalls.leave_call(chat_id)
        except NoActiveGroupCall:
            pass
        except Exception as e:
            logger.warning("Error leaving call in %s: %s", chat_id, e)
        finally:
            queue_manager.destroy(chat_id)

    async def mute(self, chat_id: int) -> None:
        await self.pytgcalls.mute(chat_id)

    async def unmute(self, chat_id: int) -> None:
        await self.pytgcalls.unmute(chat_id)

    async def set_volume(self, chat_id: int, volume: int) -> None:
        await self.pytgcalls.change_volume_call(chat_id, volume)

    async def seek(self, chat_id: int, file_path: str, seek_seconds: int, video: bool = False) -> None:
        stream = MediaStream(
            file_path,
            video_flags=MediaStream.Flags.AUTO_DETECT if video else MediaStream.Flags.IGNORE,
            ffmpeg_parameters=f"-ss {seek_seconds}",
        )
        await self.pytgcalls.play(chat_id, stream)

    async def played_time(self, chat_id: int) -> int:
        try:
            return await self.pytgcalls.time(chat_id)
        except Exception:
            return 0
