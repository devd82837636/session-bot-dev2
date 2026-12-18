from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from .. import database as db
from ..config import VERSION
from ..i18n import t
from ..utils import is_admin, uptime

router = Router(name="status")


@router.message(Command("status"))
async def cmd_status(message: Message, lang: str) -> None:
    if not await is_admin(message.from_user.id):
        await message.answer("⛔ admin only")
        return

    try:
        await db.db().command("ping")
        db_ok = "up"
    except Exception:
        db_ok = "down"

    await message.answer(
        f"<b>Status</b>\n\n"
        f"version: <code>{VERSION}</code>\n"
        f"uptime: <code>{uptime()}</code>\n"
        f"database: <code>{db_ok}</code>\n"
        f"users: <code>{await db.count_users()}</code>\n"
        f"sessions: <code>{await db.count_sessions()}</code>"
    )


@router.message(Command("terms"))
async def cmd_terms(message: Message, lang: str) -> None:
    await message.answer(t("terms", lang))


@router.message(Command("privacy"))
async def cmd_privacy(message: Message, lang: str) -> None:
    await message.answer(t("privacy", lang))
