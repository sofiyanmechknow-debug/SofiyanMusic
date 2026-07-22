"""FFmpeg availability checks and thin wrappers used at startup and for seeking."""

import asyncio
import shutil

from helpers.logger import get_logger

logger = get_logger("ffmpeg")


def is_ffmpeg_installed() -> bool:
    return shutil.which("ffmpeg") is not None


def is_ffprobe_installed() -> bool:
    return shutil.which("ffprobe") is not None


async def get_duration(file_path: str) -> int:
    """Returns duration in whole seconds using ffprobe, or 0 on failure."""
    if not is_ffprobe_installed():
        return 0
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        file_path,
    ]
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, _ = await proc.communicate()
        return int(float(stdout.decode().strip()))
    except Exception as e:
        logger.warning("ffprobe failed for %s: %s", file_path, e)
        return 0


async def seek_stream(file_path: str, seek_seconds: int, output_path: str) -> bool:
    """Produces a trimmed copy of file_path starting at seek_seconds, used to implement /seek."""
    cmd = [
        "ffmpeg", "-y",
        "-ss", str(seek_seconds),
        "-i", file_path,
        "-c", "copy",
        output_path,
    ]
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        await proc.communicate()
        return proc.returncode == 0
    except Exception as e:
        logger.error("ffmpeg seek failed: %s", e)
        return False
