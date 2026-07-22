"""Chats collection: tracks every group the bot has been added to."""

from datetime import datetime, timezone

from database import db

chats_col = db["chats"]


async def add_chat(chat_id: int, title: str = "") -> None:
    await chats_col.update_one(
        {"chat_id": chat_id},
        {
            "$setOnInsert": {
                "chat_id": chat_id,
                "added_at": datetime.now(timezone.utc),
            },
            "$set": {"title": title, "active": True},
        },
        upsert=True,
    )


async def remove_chat(chat_id: int) -> None:
    await chats_col.update_one({"chat_id": chat_id}, {"$set": {"active": False}})


async def get_all_chats() -> list[dict]:
    return [doc async for doc in chats_col.find({"active": True})]


async def total_chats_count() -> int:
    return await chats_col.count_documents({"active": True})


# --- Authorized users (per chat) ---
auth_col = db["auth_users"]


async def add_auth_user(chat_id: int, user_id: int) -> None:
    await auth_col.update_one(
        {"chat_id": chat_id, "user_id": user_id},
        {"$set": {"chat_id": chat_id, "user_id": user_id}},
        upsert=True,
    )


async def remove_auth_user(chat_id: int, user_id: int) -> None:
    await auth_col.delete_one({"chat_id": chat_id, "user_id": user_id})


async def get_auth_users(chat_id: int) -> list[int]:
    return [doc["user_id"] async for doc in auth_col.find({"chat_id": chat_id})]


async def is_auth_user(chat_id: int, user_id: int) -> bool:
    return await auth_col.find_one({"chat_id": chat_id, "user_id": user_id}) is not None


# --- Blacklisted chats ---
blacklist_col = db["blacklisted_chats"]


async def blacklist_chat(chat_id: int, reason: str = "No reason given") -> None:
    await blacklist_col.update_one(
        {"chat_id": chat_id},
        {"$set": {"chat_id": chat_id, "reason": reason}},
        upsert=True,
    )


async def whitelist_chat(chat_id: int) -> None:
    await blacklist_col.delete_one({"chat_id": chat_id})


async def is_blacklisted(chat_id: int) -> bool:
    return await blacklist_col.find_one({"chat_id": chat_id}) is not None
