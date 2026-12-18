from __future__ import annotations

import datetime as dt
from typing import Any, Dict, List, Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from .config import config

_client: Optional[AsyncIOMotorClient] = None
_db: Optional[AsyncIOMotorDatabase] = None

SETTINGS_ID = "global"

DEFAULT_SETTINGS: Dict[str, Any] = {
    "maintenance": False,
    "auto_approve": True,
    "backup_channel": config.backup_channel,
    "last_backup": None,
}


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def db() -> AsyncIOMotorDatabase:
    if _db is None:
        raise RuntimeError("Database not initialised")
    return _db


async def init_db() -> None:
    global _client, _db
    _client = AsyncIOMotorClient(config.mongo_uri, serverSelectionTimeoutMS=20000)
    await _client.admin.command("ping")
    _db = _client[config.db_name]
    await _db.users.create_index("username")
    await _db.sessions.create_index([("user_id", 1), ("created_at", -1)])
    await _db.subs.create_index("chat_id", unique=True)
    await _db.join_requests.create_index([("user_id", 1), ("chat_id", 1)], unique=True)
    await _db.backups.create_index([("created_at", -1)])
    await _db.settings.update_one({"_id": SETTINGS_ID}, {"$setOnInsert": DEFAULT_SETTINGS}, upsert=True)


async def close_db() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None


# ---------------------------------------------------------------- users


async def add_user(user_id: int, username: Optional[str], first_name: str) -> None:
    await db().users.update_one(
        {"_id": user_id},
        {
            "$set": {"username": username, "first_name": first_name, "last_seen": utcnow()},
            "$setOnInsert": {"joined_at": utcnow()},
        },
        upsert=True,
    )


async def get_user(user_id: int) -> Optional[Dict[str, Any]]:
    return await db().users.find_one({"_id": user_id})


async def count_users() -> int:
    return await db().users.count_documents({})


async def all_user_ids() -> List[int]:
    return [doc["_id"] async for doc in db().users.find({}, {"_id": 1})]


async def delete_user(user_id: int) -> int:
    result = await db().sessions.delete_many({"user_id": user_id})
    await db().users.delete_one({"_id": user_id})
    return result.deleted_count


# ------------------------------------------------------------- sessions


async def save_session(
    user_id: int,
    api_id: int,
    api_hash: str,
    session_type: str,
    session_string: str,
    phone: str = "",
) -> str:
    doc = {
        "user_id": user_id,
        "api_id": api_id,
        "api_hash": api_hash,
        "session_type": session_type,
        "session_string": session_string,
        "phone": phone,
        "created_at": utcnow(),
    }
    result = await db().sessions.insert_one(doc)
    return str(result.inserted_id)


async def sessions_of_user(user_id: int) -> List[Dict[str, Any]]:
    cursor = db().sessions.find({"user_id": user_id}).sort("created_at", -1)
    return [doc async for doc in cursor]


async def count_sessions() -> int:
    return await db().sessions.count_documents({})


async def sessions_by_type() -> List[Dict[str, Any]]:
    pipeline = [{"$group": {"_id": "$session_type", "total": {"$sum": 1}}}]
    return [doc async for doc in db().sessions.aggregate(pipeline)]


async def paged_session_users(skip: int, limit: int) -> List[Dict[str, Any]]:
    pipeline = [
        {"$group": {"_id": "$user_id", "total": {"$sum": 1}, "last": {"$max": "$created_at"}}},
        {"$sort": {"last": -1}},
        {"$skip": skip},
        {"$limit": limit},
    ]
    return [doc async for doc in db().sessions.aggregate(pipeline)]


async def count_session_users() -> int:
    pipeline = [{"$group": {"_id": "$user_id"}}, {"$count": "total"}]
    async for doc in db().sessions.aggregate(pipeline):
        return int(doc["total"])
    return 0


# ----------------------------------------------------------------- subs


async def add_sub(chat_id: int, title: str, sub_type: str, link: str) -> None:
    await db().subs.update_one(
        {"chat_id": chat_id},
        {"$set": {"title": title, "type": sub_type, "link": link, "added_at": utcnow()}},
        upsert=True,
    )


async def get_sub(chat_id: int) -> Optional[Dict[str, Any]]:
    return await db().subs.find_one({"chat_id": chat_id})


async def all_subs() -> List[Dict[str, Any]]:
    cursor = db().subs.find({}).sort("added_at", 1)
    return [doc async for doc in cursor]


async def delete_sub(chat_id: int) -> None:
    await db().subs.delete_one({"chat_id": chat_id})


async def clear_subs() -> int:
    result = await db().subs.delete_many({})
    return result.deleted_count


# ------------------------------------------------------- join requests


async def add_join_request(user_id: int, chat_id: int) -> None:
    await db().join_requests.update_one(
        {"user_id": user_id, "chat_id": chat_id},
        {"$set": {"created_at": utcnow()}},
        upsert=True,
    )


async def has_join_request(user_id: int, chat_id: int) -> bool:
    return await db().join_requests.find_one({"user_id": user_id, "chat_id": chat_id}) is not None


# -------------------------------------------------------------- settings


async def get_settings() -> Dict[str, Any]:
    doc = await db().settings.find_one({"_id": SETTINGS_ID})
    if not doc:
        return dict(DEFAULT_SETTINGS)
    merged = dict(DEFAULT_SETTINGS)
    merged.update(doc)
    return merged


async def set_setting(key: str, value: Any) -> None:
    await db().settings.update_one({"_id": SETTINGS_ID}, {"$set": {key: value}}, upsert=True)


async def last_backup() -> Optional[Dict[str, Any]]:
    return await db().backups.find_one({}, sort=[("created_at", -1)])


async def save_backup_meta(chat_id: int, message_id: int, size: int) -> None:
    await db().backups.insert_one(
        {"chat_id": chat_id, "message_id": message_id, "size": size, "created_at": utcnow()}
    )
    await set_setting("last_backup", {"chat_id": chat_id, "message_id": message_id})


# ------------------------------------------------------- dump / restore


def _serialize(value: Any) -> Any:
    if isinstance(value, ObjectId):
        return {"__oid": str(value)}
    if isinstance(value, dt.datetime):
        return {"__dt": value.isoformat()}
    if isinstance(value, dict):
        return {k: _serialize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_serialize(v) for v in value]
    return value


def _deserialize(value: Any) -> Any:
    if isinstance(value, dict):
        if "__oid" in value and len(value) == 1:
            return ObjectId(value["__oid"])
        if "__dt" in value and len(value) == 1:
            return dt.datetime.fromisoformat(value["__dt"])
        return {k: _deserialize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_deserialize(v) for v in value]
    return value


COLLECTIONS = ("users", "sessions", "subs", "settings", "join_requests")


async def dump_all() -> Dict[str, Any]:
    data: Dict[str, Any] = {}
    for name in COLLECTIONS:
        docs = [doc async for doc in db()[name].find({})]
        data[name] = [_serialize(doc) for doc in docs]
    return {"version": 1, "created_at": utcnow().isoformat(), "data": data}


async def restore_all(payload: Dict[str, Any]) -> Dict[str, int]:
    data = payload.get("data") or {}
    report: Dict[str, int] = {}
    for name in COLLECTIONS:
        docs = data.get(name) or []
        count = 0
        for raw in docs:
            doc = _deserialize(raw)
            key = doc.get("_id")
            if key is None:
                await db()[name].insert_one(doc)
            else:
                await db()[name].replace_one({"_id": key}, doc, upsert=True)
            count += 1
        report[name] = count
    return report
