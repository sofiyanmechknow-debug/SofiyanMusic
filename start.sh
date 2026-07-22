#!/usr/bin/env bash
# Sofiyan Music - start script
set -e

if [ ! -d "venv" ]; then
    echo "[setup] Creating virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate

echo "[setup] Installing/updating dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

if [ ! -f ".env" ]; then
    echo "[error] .env not found. Copy .env.example to .env and fill in your values."
    exit 1
fi

echo "[start] Launching Sofiyan Music..."
python3 bot.py
