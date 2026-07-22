"""
Sofiyan Music - Configuration
Loads and validates all environment variables required to run the bot.
"""

import sys
from os import getenv
from dotenv import load_dotenv

load_dotenv()


def _get_int(name: str, default: int | None = None) -> int:
    val = getenv(name, default)
    try:
        return int(val)
    except (TypeError, ValueError):
        print(f"[CONFIG ERROR] {name} must be an integer. Got: {val!r}")
        sys.exit(1)


def _get_int_list(name: str) -> list[int]:
    raw = getenv(name, "")
    if not raw.strip():
        return []
    out = []
    for chunk in raw.replace(",", " ").split():
        try:
            out.append(int(chunk))
        except ValueError:
            pass
    return out


def _get_bool(name: str, default: bool = False) -> bool:
    raw = getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "y", "on")


# ---------------------------------------------------------------------------
# Telegram API credentials (https://my.telegram.org)
# ---------------------------------------------------------------------------
API_ID: int = _get_int("API_ID", 0)
API_HASH: str = getenv("API_HASH", "")

# ---------------------------------------------------------------------------
# Bot credentials
# ---------------------------------------------------------------------------
BOT_TOKEN: str = getenv("BOT_TOKEN", "")

# Pyrogram string session for the "assistant" userbot account that actually
# joins voice chats (bot accounts cannot join VCs on Telegram).
STRING_SESSION: str = getenv("STRING_SESSION", "")

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
MONGO_DB_URI: str = getenv("MONGO_DB_URI", "mongodb://localhost:27017")
DB_NAME: str = getenv("DB_NAME", "SofiyanMusic")

# ---------------------------------------------------------------------------
# Ownership / logging / support
# ---------------------------------------------------------------------------
OWNER_ID: int = _get_int("OWNER_ID", 0)
LOGGER_ID: int = _get_int("LOGGER_ID", 0)
SUPPORT_CHAT: str = getenv("SUPPORT_CHAT", "")
SUPPORT_CHANNEL: str = getenv("SUPPORT_CHANNEL", "")
UPDATES_CHANNEL: str = getenv("UPDATES_CHANNEL", "")

SUDO_USERS: list[int] = _get_int_list("SUDO_USERS")

# ---------------------------------------------------------------------------
# Optional third-party keys
# ---------------------------------------------------------------------------
SPOTIFY_CLIENT_ID: str = getenv("SPOTIFY_CLIENT_ID", "")
SPOTIFY_CLIENT_SECRET: str = getenv("SPOTIFY_CLIENT_SECRET", "")
GENIUS_API_TOKEN: str = getenv("GENIUS_API_TOKEN", "")

# ---------------------------------------------------------------------------
# Behaviour
# ---------------------------------------------------------------------------
DURATION_LIMIT_MIN: int = _get_int("DURATION_LIMIT_MIN", 120)
AUTO_LEAVE_SECONDS: int = _get_int("AUTO_LEAVE_SECONDS", 300)
DEFAULT_VOLUME: int = _get_int("DEFAULT_VOLUME", 100)
COMMAND_PREFIXES: list[str] = list(getenv("COMMAND_PREFIXES", "/ ! .").replace(" ", ""))
BOT_NAME: str = getenv("BOT_NAME", "🎵 Sofiyan Music")
BOT_USERNAME: str = getenv("BOT_USERNAME", "SofiyanMusicBot")

# Rate limiting
FLOOD_MAX_CALLS: int = _get_int("FLOOD_MAX_CALLS", 5)
FLOOD_WINDOW_SECONDS: int = _get_int("FLOOD_WINDOW_SECONDS", 10)

# Cache / download paths
CACHE_DIR: str = getenv("CACHE_DIR", "cache")
DOWNLOADS_DIR: str = getenv("DOWNLOADS_DIR", "downloads")
LOGS_DIR: str = getenv("LOGS_DIR", "logs")

# ---------------------------------------------------------------------------
# Validation (only enforced when actually starting the bot, not on import
# for tooling/tests)
# ---------------------------------------------------------------------------
REQUIRED_VARS = {
    "API_ID": API_ID,
    "API_HASH": API_HASH,
    "BOT_TOKEN": BOT_TOKEN,
    "STRING_SESSION": STRING_SESSION,
    "MONGO_DB_URI": MONGO_DB_URI,
    "OWNER_ID": OWNER_ID,
}


def validate_config() -> None:
    missing = [k for k, v in REQUIRED_VARS.items() if not v]
    if missing:
        print(
            "[CONFIG ERROR] Missing required environment variables: "
            + ", ".join(missing)
            + "\nCopy .env.example to .env and fill in the values."
        )
        sys.exit(1)
