from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from ..config import config
from ..i18n import t
from ..utils import is_admin

router = Router(name="support")


@router.message(Command("support"))
async def cmd_support(message: Message, command: CommandObject, lang: str) -> None:
    text = (command.args or "").strip()
    if not text:
        await message.answer(t("support_ask", lang))
        return

    user = message.from_user
    await message.bot.send_message(
        config.primary_admin,
        f"<b>Support</b>\n"
        f"id: <code>{user.id}</code>\n"
        f"username: @{user.username or '—'}\n"
        f"lang: <code>{lang}</code>\n\n"
        f"{text}\n\n"
        f"<i>Reply to this message to answer.</i>",
    )
    await message.answer(t("support_sent", lang))


@router.message(F.reply_to_message.forward_origin)
async def admin_reply(message: Message, lang: str) -> None:
    if not await is_admin(message.from_user.id):
        return
    origin = message.reply_to_message.forward_origin
    target = getattr(origin, "sender_user", None)
    if target is None or not message.text:
        return

    await message.bot.send_message(
        target.id, t("support_reply", await _lang(target.id)) + "\n\n" + message.text
    )
    await message.answer("✅ bhej diya")


async def _lang(user_id: int) -> str:
    from .. import database as db

    return await db.user_lang(user_id)
