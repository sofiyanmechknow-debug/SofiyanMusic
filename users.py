"""User collection: tracks every user who has started or interacted with the bot."""

from datetime import datetime, timezone
from typing import Optional

from database import db

users_col = db["users"]


async def add_user(user_id: int, first_name: str = "", username: Optional[str] = None) -> None:
    await users_col.update_one(
        {"user_id": user_id},
        {
            "$setOnInsert": {
                "user_id": user_id,
                "joined_at": datetime.now(timezone.utc),
            },
            "$set": {
                "first_name": first_name,
                "username": username,
                "last_seen": datetime.now(timezone.utc),
            },
        },
        upsert=True,
    )


async def is_user_exist(user_id: int) -> bool:
    return await users_col.find_one({"user_id": user_id}) is not None


async def get_all_users() -> list[dict]:
    return [doc async for doc in users_col.find({})]


async def total_users_count() -> int:
    return await users_col.count_documents({})


async def delete_user(user_id: int) -> None:
    await users_col.delete_one({"user_id": user_id})


# --- Global ban (gban) ---
gban_col = db["gbanned_users"]


async def gban_user(user_id: int, reason: str = "No reason given") -> None:
    await gban_col.update_one(
        {"user_id": user_id},
        {"$set": {"user_id": user_id, "reason": reason, "banned_at": datetime.now(timezone.utc)}},
        upsert=True,
    )


async def ungban_user(user_id: int) -> None:
    await gban_col.delete_one({"user_id": user_id})


async def is_gbanned(user_id: int) -> bool:
    return await gban_col.find_one({"user_id": user_id}) is not None


async def get_gban_list() -> list[dict]:
    return [doc async for doc in gban_col.find({})]
