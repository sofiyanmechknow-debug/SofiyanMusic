# 🎵 Sofiyan Music

A modular, production-ready Telegram **Voice Chat Music Bot** built with Pyrogram + PyTgCalls + yt-dlp + MongoDB.

- **Bot:** 🎵 Sofiyan Music (`@SofiyanMusicBot`)
- **Language:** Python 3.11+
- **Framework:** Pyrogram 2.x
- **Voice engine:** PyTgCalls 2.x
- **Downloader:** yt-dlp
- **Database:** MongoDB (Motor)
- **Player:** FFmpeg

---

## ⚠️ Read this first — how multi-platform playback actually works

Telegram bot accounts **cannot** join voice chats. This project uses two clients:
a bot account for commands/UI, and a regular Telegram account (the "assistant",
logged in via `STRING_SESSION`) that actually joins the VC and streams audio.
This is the standard architecture for every VC music bot — there is no way
around it on Telegram's platform.

Similarly, **Spotify, Apple Music, Deezer, and JioSaavn do not offer free public
APIs for downloading playable audio.** For those platforms, Sofiyan Music
resolves the track's title/artist metadata (via Spotify's official Web API
when `SPOTIFY_CLIENT_ID`/`SPOTIFY_CLIENT_SECRET` are set, or via lightweight
page-metadata lookups for Apple Music/JioSaavn, or via Deezer's public API),
then searches YouTube for the best match and streams that. SoundCloud links
work natively through yt-dlp's built-in extractor. This is exactly how other
bots in this space handle these links, and it's disclosed here instead of
being silently glossed over.

---

## ✨ Features

**Playback:** `/play`, `/vplay`, `/pause`, `/resume`, `/skip [n]`, `/stop`, `/end`,
`/seek`, `/replay`, `/current`

**Queue:** `/queue`, `/shuffle`, `/loop`, `/remove`, `/clearqueue`

**Discovery:** song name search, direct YouTube/Spotify/Apple Music/Deezer/
JioSaavn/SoundCloud links, `/song` and `/video` (download as file), `/lyrics`

**Playlists:** `/playlist create|add|remove|show|list|delete`

**Admin:** `/auth`, `/unauth`, `/authusers`, `/247`, `/volume`, `/mute`, `/unmute`,
`/restartstream`, `/gban`, `/ungban`, `/blacklistchat`, `/whitelistchat`,
anonymous-admin aware permission checks

**Owner tools:** `/broadcast`, `/pbroadcast`, `/restart`, `/update`, `/stats`

**Utility:** `/start`, `/help`, `/ping`, `/settings`

**Under the hood:** MongoDB persistence (users/chats/settings/auth/playlists/
history/stats), local disk caching of downloaded tracks, sliding-window flood
control, auto-leave on empty queue (unless 24/7 mode is on), auto-generated
"Now Playing" thumbnails, rotating log files + optional log channel.

---

## 📁 Project Structure

```
SofiyanMusic/
├── bot.py                  # Entrypoint
├── config.py                # Env var loading & validation
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── sofiyanmusic.service     # systemd unit
├── start.sh
├── .env.example
├── .gitignore
├── core/
│   ├── clients.py           # Pyrogram bot + assistant clients, shared calls instance
│   ├── call.py               # PyTgCalls wrapper (join/play/pause/seek/mute/volume)
│   └── session_generator.py # Utility to generate STRING_SESSION
├── plugins/
│   ├── start.py  help.py  play.py  pause.py  resume.py  skip.py  stop.py
│   ├── queue.py  admin.py  auth.py  settings.py  stats.py  ping.py
│   ├── lyrics.py  playlist.py  broadcast.py  restart.py
├── helpers/
│   ├── youtube.py  spotify.py  thumb.py  logger.py  decorators.py
│   ├── filters.py  inline.py  queue.py  cache.py  ffmpeg.py  stream.py  voice.py
├── database/
│   ├── users.py  groups.py  settings.py  stats.py  playlist.py
├── strings/                 # Localization strings
├── cache/  downloads/  logs/  assets/
```

---

## 🔧 Configuration

Copy `.env.example` to `.env` and fill in:

| Variable | Description |
|---|---|
| `API_ID` / `API_HASH` | From https://my.telegram.org |
| `BOT_TOKEN` | From [@BotFather](https://t.me/BotFather) |
| `STRING_SESSION` | Assistant account session — generate with `python3 -m core.session_generator` |
| `MONGO_DB_URI` | MongoDB connection string |
| `OWNER_ID` | Your numeric Telegram user ID |
| `LOGGER_ID` | Log channel/group ID (bot must be an admin there) |
| `SUPPORT_CHAT` / `SUPPORT_CHANNEL` / `UPDATES_CHANNEL` | Shown in `/start` |
| `SPOTIFY_CLIENT_ID` / `SPOTIFY_CLIENT_SECRET` | Optional, enables proper Spotify metadata resolution |
| `GENIUS_API_TOKEN` | Optional, improves `/lyrics` fallback coverage |

---

## 🖥️ Installation — Ubuntu VPS

```bash
sudo apt update && sudo apt install -y python3-pip python3-venv ffmpeg git

git clone <your-repo-url> SofiyanMusic
cd SofiyanMusic
cp .env.example .env
nano .env   # fill in your values

chmod +x start.sh
./start.sh
```

To run it as a background service instead of a foreground process, use the
provided systemd unit:

```bash
sudo cp sofiyanmusic.service /etc/systemd/system/sofiyanmusic@$(whoami).service
sudo systemctl daemon-reload
sudo systemctl enable --now sofiyanmusic@$(whoami)
sudo systemctl status sofiyanmusic@$(whoami)
```

---

## 🪟 Installation — Windows

```powershell
# Install Python 3.11+ from python.org (check "Add to PATH")
# Install FFmpeg and add its /bin folder to PATH: https://ffmpeg.org/download.html

git clone <your-repo-url> SofiyanMusic
cd SofiyanMusic
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
notepad .env
python bot.py
```

---

## 🐳 Installation — Docker

```bash
cp .env.example .env
nano .env   # fill in your values (MONGO_DB_URI is overridden by compose)

docker compose up -d --build
docker compose logs -f sofiyan_music
```

---

## 🚂 Deployment — Railway

1. Push this repository to GitHub.
2. On [railway.app](https://railway.app), create a **New Project → Deploy from GitHub repo**.
3. Add a **MongoDB** plugin (or use MongoDB Atlas) and copy its connection string.
4. In your service's **Variables** tab, add every variable from `.env.example`
   (set `MONGO_DB_URI` to your Atlas/Railway Mongo URL).
5. Railway auto-detects the `Dockerfile`. Set the **Start Command** to
   `python3 bot.py` if it isn't picked up automatically.
6. Deploy. Check the build logs for the FFmpeg/yt-dlp startup checks to confirm
   a healthy boot.

---

## 🎨 Deployment — Render

1. Push this repository to GitHub.
2. On [render.com](https://render.com), create a **New → Background Worker**
   (not a Web Service — this bot doesn't serve HTTP).
3. Set the **Runtime** to Docker (it will use the included `Dockerfile`).
4. Add all variables from `.env.example` under **Environment**.
5. Use MongoDB Atlas for `MONGO_DB_URI` (Render doesn't host MongoDB directly).
6. Deploy and check the logs.

---

## 🩺 Health checks on startup

On every boot, `bot.py` automatically:
- Verifies `ffmpeg` is installed and on `PATH`.
- Verifies `yt-dlp` imports correctly.
- Creates `cache/`, `downloads/`, and `logs/` if missing.
- Ensures MongoDB indexes exist (users, chats, auth users, settings, playlists).
- Sends a startup confirmation to `LOGGER_ID` if configured.

---

## 📜 License

Provided as-is for personal and educational use. Respect the Terms of Service
of Telegram, YouTube, Spotify, Apple Music, Deezer, JioSaavn, and SoundCloud
when deploying and operating this bot.
