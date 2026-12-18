from __future__ import annotations

import html
import time
from typing import Any, Dict, Iterable, List, Optional

from aiogram import Bot
from aiogram.types import User

from .config import VERSION, config

START_TS = time.time()


def is_owner(user_id: int) -> bool:
    return user_id in config.admin_ids


async def is_admin(user_id: int) -> bool:
    if is_owner(user_id):
        return True
    mods = (await _mods()).get("mods") or []
    return user_id in mods


async def _mods() -> Dict[str, Any]:
    from . import database as db

    return await db.get_settings()


def esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""))


def mask_phone(phone: str) -> str:
    if not phone or len(phone) < 6:
        return phone or "—"
    return phone[:3] + "*" * (len(phone) - 5) + phone[-2:]


def uptime() -> str:
    total = int(time.time() - START_TS)
    hours, rem = divmod(total, 3600)
    minutes, seconds = divmod(rem, 60)
    return f"{hours}h {minutes}m {seconds}s"


def fmt_dt(value: Any) -> str:
    try:
        return value.strftime("%d %b %Y, %H:%M")
    except Exception:
        return "—"


def sparkline(values: List[int]) -> str:
    chars = "▁▂▃▄▅▆▇█"
    if not values:
        return "—"
    top = max(values) or 1
    return "".join(chars[min(7, int(v / top * 7))] for v in values)


def username_of(user: Optional[Dict[str, Any] | User]) -> str:
    if user is None:
        return "—"
    raw = user.get("username") if isinstance(user, dict) else getattr(user, "username", None)
    return f"@{raw}" if raw else "—"


def display_name(user: Optional[Dict[str, Any] | User]) -> str:
    if user is None:
        return "Unknown"
    if isinstance(user, dict):
        return f"{esc(user.get('first_name') or '')} [<code>{user.get('_id')}</code>]".strip()
    return f"{esc(getattr(user, 'first_name', '') or '')} [<code>{getattr(user, 'id', '')}</code>]".strip()


def chunk(items: List[Any], size: int) -> Iterable[List[Any]]:
    for index in range(0, len(items), size):
        yield items[index:index + size]


def pages(total: int, per_page: int) -> int:
    return max(1, (total + per_page - 1) // per_page)


async def typing(bot: Bot, chat_id: int) -> None:
    try:
        await bot.send_chat_action(chat_id, "typing")
    except Exception:
        pass


def version() -> str:
    return VERSION
