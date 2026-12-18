from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from .. import database as db
from ..i18n import t
from ..keyboards import my_session_detail, my_sessions
from ..utils import esc, mask_phone

router = Router(name="mysessions")


def _txt(session) -> BufferedInputFile:
    body = (
        f"type: {session['session_type']}\n"
        f"api_id: {session['api_id']}\n"
        f"api_hash: {session['api_hash']}\n"
        f"phone: {session.get('phone', '')}\n"
        f"created: {session['created_at']}\n\n"
        f"{session['session_string']}\n"
    )
    return BufferedInputFile(body.encode("utf-8"), filename=f"session_{session['session_type']}.txt")


@router.message(Command("mysessions"))
async def cmd_my(message: Message, lang: str) -> None:
    await _render(message, lang)


async def _render(message: Message, lang: str) -> None:
    sessions = await db.sessions_of_user(message.from_user.id)
    if not sessions:
        await message.answer(t("mysessions_empty", lang))
        return
    items = [
        {
            "id": str(s["_id"]),
            "label": s.get("nickname") or f"{s['session_type']} · {mask_phone(s.get('phone', ''))}",
            "type": s["created_at"].strftime("%d %b"),
        }
        for s in sessions
    ]
    await message.answer(
        t("mysessions_header", lang, count=len(sessions)), reply_markup=my_sessions(items, lang)
    )


@router.callback_query(F.data.startswith("my:"))
async def cb_my(callback: CallbackQuery, lang: str) -> None:
    sessions = await db.sessions_of_user(callback.from_user.id)
    if not sessions:
        await callback.message.edit_text(t("mysessions_empty", lang))
        await callback.answer()
        return
    items = [
        {
            "id": str(s["_id"]),
            "label": s.get("nickname") or f"{s['session_type']} · {mask_phone(s.get('phone', ''))}",
            "type": s["created_at"].strftime("%d %b"),
        }
        for s in sessions
    ]
    await callback.message.edit_text(
        t("mysessions_header", lang, count=len(sessions)), reply_markup=my_sessions(items, lang)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("myv:"))
async def cb_view(callback: CallbackQuery, lang: str) -> None:
    session = await db.get_session(callback.data.split(":")[1])
    if not session or session["user_id"] != callback.from_user.id:
        await callback.answer("—")
        return
    await callback.message.edit_text(
        f"<b>{esc(session['session_type'])}</b>\n"
        f"api_id: <code>{session['api_id']}</code>\n"
        f"phone: <code>{esc(mask_phone(session.get('phone', '')))}</code>\n"
        f"{session['created_at'].strftime('%d %b %Y, %H:%M')}\n\n"
        f"<code>{esc(session['session_string'])}</code>",
        reply_markup=my_session_detail(str(session["_id"]), lang),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("myr:"))
async def cb_revoke(callback: CallbackQuery, lang: str) -> None:
    session_id = callback.data.split(":")[1]
    await db.delete_session(session_id, callback.from_user.id)
    await callback.answer(t("session_deleted", lang))
    await callback.message.edit_text(t("mysessions_empty", lang))


@router.callback_query(F.data.startswith("dl:"))
async def cb_download(callback: CallbackQuery, lang: str) -> None:
    session = await db.get_session(callback.data.split(":")[1])
    if not session or session["user_id"] != callback.from_user.id:
        await callback.answer("—")
        return
    await callback.message.answer_document(_txt(session))
    await callback.answer()
