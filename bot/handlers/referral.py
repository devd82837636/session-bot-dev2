from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from .. import database as db
from ..i18n import t

router = Router(name="referral")


@router.message(Command("invite"))
async def cmd_invite(message: Message, lang: str) -> None:
    me = await message.bot.get_me()
    link = f"https://t.me/{me.username}?start=ref_{message.from_user.id}"
    count = await db.ref_count(message.from_user.id)
    await message.answer(t("referral", lang, link=link, count=count))
