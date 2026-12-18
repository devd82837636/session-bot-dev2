from __future__ import annotations

import asyncio

TIMEOUT = 45


async def validate_telethon(session_string: str, api_id: int, api_hash: str) -> str | None:
    from telethon import TelegramClient
    from telethon.sessions import StringSession

    client = TelegramClient(StringSession(session_string), int(api_id), api_hash)
    try:
        await asyncio.wait_for(client.connect(), TIMEOUT)
        me = await asyncio.wait_for(client.get_me(), TIMEOUT)
        if me is None:
            return None
        if me.username:
            return f"@{me.username}"
        return f"{me.first_name or ''} ({me.id})".strip()
    except Exception:
        return None
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass


async def validate_pyrogram(session_string: str, api_id: int, api_hash: str) -> str | None:
    from pyrogram import Client

    client = Client(
        ":memory:",
        api_id=int(api_id),
        api_hash=api_hash,
        in_memory=True,
        session_string=session_string,
        no_updates=True,
    )
    try:
        await asyncio.wait_for(client.connect(), TIMEOUT)
        me = await asyncio.wait_for(client.get_me(), TIMEOUT)
        if me is None:
            return None
        if me.username:
            return f"@{me.username}"
        return f"{me.first_name or ''} ({me.id})".strip()
    except Exception:
        return None
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass


async def validate(session_type: str, session_string: str, api_id: int, api_hash: str) -> str | None:
    if session_type == "telethon":
        return await validate_telethon(session_string, api_id, api_hash)
    return await validate_pyrogram(session_string, api_id, api_hash)
