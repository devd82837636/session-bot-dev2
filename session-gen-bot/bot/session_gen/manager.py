from __future__ import annotations

import time
from typing import Any, Dict, Optional

from ..config import config

ACTIVE: Dict[int, tuple[float, Any]] = {}
TTL = config.session_ttl_minutes * 60


def put(user_id: int, client: Any) -> None:
    ACTIVE[user_id] = (time.time(), client)


def get(user_id: int) -> Optional[Any]:
    item = ACTIVE.get(user_id)
    if not item:
        return None
    created, client = item
    if time.time() - created > TTL:
        ACTIVE.pop(user_id, None)
        return None
    return client


def touch(user_id: int) -> None:
    if user_id in ACTIVE:
        ACTIVE[user_id] = (time.time(), ACTIVE[user_id][1])


async def drop(user_id: int) -> None:
    item = ACTIVE.pop(user_id, None)
    if not item:
        return
    try:
        await item[1].close()
    except Exception:
        pass


async def cleanup() -> None:
    now = time.time()
    for user_id, (created, client) in list(ACTIVE.items()):
        if now - created <= TTL:
            continue
        ACTIVE.pop(user_id, None)
        try:
            await client.close()
        except Exception:
            pass
