from __future__ import annotations

from typing import Any, Dict, List

from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery, ChatJoinRequest, Message

from .. import database as db
from ..i18n import t
from ..keyboards import force_sub, main_menu

router = Router(name="forcesub")

MEMBER_STATUS = {"creator", "administrator", "member"}


def _status(member: Any) -> str:
    return str(getattr(member, "status", "")).split(".")[-1].lower()


async def is_member(bot: Bot, chat_id: int, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id, user_id)
    except Exception:
        return False
    status = _status(member)
    if status in MEMBER_STATUS:
        return True
    return status == "restricted" and bool(getattr(member, "is_member", False))


async def needs_sub(bot: Bot, user_id: int) -> List[Dict[str, Any]]:
    subs = await db.all_subs()
    missing: List[Dict[str, Any]] = []
    for sub in subs:
        if await db.has_join_request(user_id, sub["chat_id"]):
            continue
        if await is_member(bot, sub["chat_id"], user_id):
            continue
        missing.append(sub)
    return missing


async def send_force_sub(message: Message, missing: List[Dict[str, Any]], lang: str) -> None:
    await message.answer(t("force_sub", lang), reply_markup=force_sub(missing, lang))


@router.callback_query(F.data == "vsub:check")
async def verify_sub(callback: CallbackQuery, bot: Bot, lang: str) -> None:
    missing = await needs_sub(bot, callback.from_user.id)
    if missing:
        await callback.answer(t("force_sub_pending", lang), show_alert=True)
        try:
            await callback.message.edit_reply_markup(reply_markup=force_sub(missing, lang))
        except Exception:
            pass
        return
    await callback.answer(t("force_sub_ok", lang), show_alert=True)
    await callback.message.edit_text(
        t("start", lang, name=callback.from_user.first_name or "dost"), reply_markup=main_menu(lang)
    )


@router.chat_join_request()
async def on_join_request(update: ChatJoinRequest, bot: Bot) -> None:
    sub = await db.get_sub(update.chat.id)
    if not sub:
        return
    await db.add_join_request(update.from_user.id, update.chat.id)
    settings = await db.get_settings()
    if settings.get("auto_approve") and sub.get("type") in {"request", "auto"}:
        try:
            await bot.approve_chat_join_request(update.chat.id, update.from_user.id)
        except Exception:
            pass
    try:
        lang = await db.user_lang(update.from_user.id)
        await bot.send_message(update.from_user.id, t("force_sub_pending", lang),
                               reply_markup=force_sub(await db.all_subs(), lang))
    except Exception:
        pass
