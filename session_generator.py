"""Standalone utility to generate a Pyrogram STRING_SESSION for the assistant account.

Run with:
    python3 -m core.session_generator

You will be prompted for your phone number and the login code Telegram sends you.
Paste the resulting string into your .env as STRING_SESSION.
"""

import asyncio

from pyrogram import Client

from os import getenv
from dotenv import load_dotenv

load_dotenv()


async def main() -> None:
    api_id = int(getenv("API_ID", "0"))
    api_hash = getenv("API_HASH", "")

    if not api_id or not api_hash:
        print("Please set API_ID and API_HASH in your .env before running this.")
        return

    async with Client("session_gen", api_id=api_id, api_hash=api_hash, in_memory=True) as client:
        session_string = await client.export_session_string()
        print("\nYour STRING_SESSION (keep this secret!):\n")
        print(session_string)
        print("\nPaste this into your .env file as STRING_SESSION=...\n")


if __name__ == "__main__":
    asyncio.run(main())
