"""Generates a 'Now Playing' thumbnail image by overlaying track info on the video thumbnail."""

from __future__ import annotations

import os
import textwrap

import aiohttp
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import config
from helpers.logger import get_logger

logger = get_logger("thumb")

_ASSETS_DIR = "assets"
_DEFAULT_FONT = os.path.join(_ASSETS_DIR, "font.ttf")


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(_DEFAULT_FONT, size)
    except Exception:
        return ImageFont.load_default()


async def _download_image(url: str, dest: str) -> bool:
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    return False
                with open(dest, "wb") as f:
                    f.write(await resp.read())
        return True
    except Exception as e:
        logger.warning("Thumbnail download failed: %s", e)
        return False


async def generate_thumbnail(title: str, channel: str, duration: str, thumb_url: str, video_id: str) -> str | None:
    """Builds a styled now-playing card. Returns the output file path, or None on failure."""
    os.makedirs(config.CACHE_DIR, exist_ok=True)
    raw_path = os.path.join(config.CACHE_DIR, f"raw_{video_id}.jpg")
    out_path = os.path.join(config.CACHE_DIR, f"thumb_{video_id}.jpg")

    if os.path.exists(out_path):
        return out_path

    if not await _download_image(thumb_url, raw_path):
        return None

    try:
        base = Image.open(raw_path).convert("RGBA").resize((1280, 720))

        # Blurred, darkened background
        bg = base.filter(ImageFilter.GaussianBlur(18))
        overlay = Image.new("RGBA", bg.size, (0, 0, 0, 140))
        bg = Image.alpha_composite(bg, overlay)

        # Centered, sharp cover art
        cover_size = 420
        cover = base.resize((cover_size, cover_size))
        cover_pos = ((bg.width - cover_size) // 2, 90)
        bg.paste(cover, cover_pos)

        draw = ImageDraw.Draw(bg)
        title_font = _load_font(48)
        sub_font = _load_font(30)

        wrapped_title = textwrap.fill(title, width=32)
        title_y = cover_pos[1] + cover_size + 30
        draw.multiline_text(
            (bg.width / 2, title_y), wrapped_title, font=title_font,
            fill="white", anchor="ma", align="center",
        )

        sub_text = f"{channel}  •  {duration}"
        draw.text(
            (bg.width / 2, bg.height - 60), sub_text, font=sub_font,
            fill=(220, 220, 220), anchor="ma", align="center",
        )

        bg.convert("RGB").save(out_path, quality=92)
        return out_path
    except Exception as e:
        logger.error("Thumbnail generation failed: %s", e)
        return None
    finally:
        if os.path.exists(raw_path):
            try:
                os.remove(raw_path)
            except OSError:
                pass
