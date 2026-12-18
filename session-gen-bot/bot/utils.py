from __future__ import annotations

import html
from typing import Any, Dict, Iterable, List

from aiogram.types import User

from .config import config


def is_admin(user_id: int) -> bool:
    return user_id in config.admin_ids


def esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""))


def username_of(user: Dict[str, Any] | User | None) -> str:
    if user is None:
        return "—"
    if isinstance(user, dict):
        raw = user.get("username")
    else:
        raw = getattr(user, "username", None)
    return f"@{raw}" if raw else "—"


def display_name(user: Dict[str, Any] | User | None) -> str:
    if user is None:
        return "Unknown"
    if isinstance(user, dict):
        name = user.get("first_name") or ""
        uid = user.get("_id")
    else:
        name = getattr(user, "first_name", "") or ""
        uid = getattr(user, "id", "")
    return f"{esc(name)} [<code>{uid}</code>]".strip()


def chunk(items: List[Any], size: int) -> Iterable[List[Any]]:
    for index in range(0, len(items), size):
        yield items[index:index + size]


def pages(total: int, per_page: int) -> int:
    return max(1, (total + per_page - 1) // per_page)
