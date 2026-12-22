from __future__ import annotations

import datetime as dt
from typing import Any, Dict, List, Optional

from bson import ObjectId

from .database import db, utcnow


async def set_health(session_id: str, ok: bool) -> None:
    try:
        await db().sessions.update_one(
            {"_id": ObjectId(session_id)}, {"$set": {"verified": ok, "last_check": utcnow()}}
        )
    except Exception:
        pass


async def all_sessions(limit: int = 200, unverified_only: bool = False) -> List[Dict[str, Any]]:
    query: Dict[str, Any] = {"verified": {"$ne": True}} if unverified_only else {}
    cursor = db().sessions.find(query).limit(limit)
    return [doc async for doc in cursor]


async def purge_unverified() -> int:
    result = await db().sessions.delete_many({"verified": False})
    return result.deleted_count


async def count_unverified() -> int:
    return await db().sessions.count_documents({"verified": False})


async def log_event(kind: str, user_id: int, extra: str = "") -> None:
    await db().events.insert_one(
        {"kind": kind, "user_id": user_id, "extra": extra, "created_at": utcnow()}
    )
