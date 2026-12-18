from __future__ import annotations

from typing import Any, Dict, List

from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery, ChatJoinRequest, Message

from .. import database as db
from ..keyboards import force_sub, main_menu
from ..texts import t

router = Router(name="forcesub")

MEMBER_STATUS = {"creator", "administrator", "member"}


def _status(member: Any) -> str:
    raw = getattr(member, "status", "")
    return str(raw).split(".")[-1].lower()


async def is_member(bot: Bot, chat_id: int, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id, user_id)
    except Exception:
        return False
    status = _status(member)
    if status in MEMBER_STATUS:
        return True
    if status == "restricted" and getattr(member, "is_member", False):
        return True
    return False


async def needs_sub(bot: Bot, user_id: int) -> List[Dict[str, Any]]:
    subs = await db.all_subs()
    if not subs:
        return []
    missing: List[Dict[str, Any]] = []
    for sub in subs:
        if await db.has_join_request(user_id, sub["chat_id"]):
            continue
        if await is_member(bot, sub["chat_id"], user_id):
            continue
        missing.append(sub)
    return missing


async def send_force_sub(message: Message, missing: List[Dict[str, Any]]) -> None:
    await message.answer(t("force_sub"), reply_markup=force_sub(missing))


@router.callback_query(F.data == "vsub:check")
async def verify_sub(callback: CallbackQuery, bot: Bot) -> None:
    missing = await needs_sub(bot, callback.from_user.id)
    if missing:
        await callback.answer(t("force_sub_pending"), show_alert=True)
        try:
            await callback.message.edit_reply_markup(reply_markup=force_sub(missing))
        except Exception:
            pass
        return
    await callback.answer(t("force_sub_ok"), show_alert=True)
    await callback.message.edit_text(
        t("start", name=callback.from_user.first_name or "dost"), reply_markup=main_menu()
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
        await bot.send_message(
            update.from_user.id,
            "✅ Join request mil gayi. Approve hone ke baad <b>Verify</b> dabao.",
            reply_markup=force_sub(await db.all_subs()),
        )
    except Exception:
        pass
