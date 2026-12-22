from __future__ import annotations

import asyncio
from typing import Any, Dict

TIMEOUT = 45


def _empty() -> Dict[str, Any]:
    return {"ok": False, "username": None, "name": None, "user_id": None, "dc_id": None}


async def _telethon(string: str, api_id: int, api_hash: str) -> Dict[str, Any]:
    from telethon import TelegramClient
    from telethon.sessions import StringSession

    client = TelegramClient(StringSession(string), int(api_id), api_hash)
    try:
        await asyncio.wait_for(client.connect(), TIMEOUT)
        me = await asyncio.wait_for(client.get_me(), TIMEOUT)
        if me is None:
            return _empty()
        return {
            "ok": True,
            "username": me.username,
            "name": me.first_name,
            "user_id": me.id,
            "dc_id": client.session.dc_id,
        }
    except Exception:
        return _empty()
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass


async def _pyrogram(string: str, api_id: int, api_hash: str) -> Dict[str, Any]:
    from pyrogram import Client

    client = Client(
        ":memory:",
        api_id=int(api_id),
        api_hash=api_hash,
        in_memory=True,
        session_string=string,
        no_updates=True,
    )
    try:
        await asyncio.wait_for(client.connect(), TIMEOUT)
        me = await asyncio.wait_for(client.get_me(), TIMEOUT)
        if me is None:
            return _empty()
        dc_id = None
        try:
            dc_id = await client.storage.dc_id()
        except Exception:
            pass
        return {"ok": True, "username": me.username, "name": me.first_name, "user_id": me.id, "dc_id": dc_id}
    except Exception:
        return _empty()
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass


async def validate_info(session_type: str, string: str, api_id: int, api_hash: str) -> Dict[str, Any]:
    if session_type == "telethon":
        return await _telethon(string, api_id, api_hash)
    return await _pyrogram(string, api_id, api_hash)


async def validate(session_type: str, string: str, api_id: int, api_hash: str) -> str | None:
    info = await validate_info(session_type, string, api_id, api_hash)
    if not info["ok"]:
        return None
    if info["username"]:
        return f"@{info['username']}"
    return f"{info['name'] or ''} ({info['user_id']})".strip()
