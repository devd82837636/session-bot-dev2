from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from .. import database as db
from ..config import config, VERSION
from ..i18n import normalize, native_name, t
from ..keyboards import info_menu, langs, main_menu
from ..session_gen import manager

router = Router(name="start")


@router.message(CommandStart(deep_link=True))
async def cmd_start_ref(message: Message, state: FSMContext, command: CommandObject, lang: str) -> None:
    await _enter(message, state, lang, command.args)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, lang: str) -> None:
    await _enter(message, state, lang, None)


async def _enter(message: Message, state: FSMContext, lang: str, payload: str | None) -> None:
    user = message.from_user
    await state.clear()
    await manager.drop(user.id)

    stored = await db.get_user(user.id)
    if stored is None:
        await db.add_user(
            user.id, user.username, user.first_name or "",
            normalize(getattr(user, "language_code", None)),
        )
        await db.reset_fail(user.id)
        if payload and payload.startswith("ref_"):
            ref = payload[4:]
            if ref.lstrip("-").isdigit():
                await db.add_referral(int(ref), user.id)
        await message.answer(t("lang_header", lang), reply_markup=langs(lang))
        return

    await db.add_user(user.id, user.username, user.first_name or "", lang)
    await db.reset_fail(user.id)

    if payload and payload.startswith("ref_"):
        ref = payload[4:]
        if ref.lstrip("-").isdigit():
            await db.add_referral(int(ref), user.id)

    last = stored.get("last_seen")
    if last:
        await message.answer(
            t("start_back", lang, name=user.first_name or "dost", last=last.strftime("%d %b")),
            reply_markup=main_menu(lang),
        )
    else:
        await message.answer(t("start", lang, name=user.first_name or "dost"), reply_markup=main_menu(lang))


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext, lang: str) -> None:
    await state.clear()
    await manager.drop(message.from_user.id)
    await message.answer(t("cancelled", lang), reply_markup=main_menu(lang))


@router.message(Command("language"))
async def cmd_language(message: Message, lang: str) -> None:
    await message.answer(t("lang_header", lang), reply_markup=langs(lang))


@router.callback_query(F.data == "menu:home")
async def menu_home(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.clear()
    await callback.message.edit_text(
        t("start", lang, name=callback.from_user.first_name or "dost"), reply_markup=main_menu(lang)
    )
    await callback.answer()


@router.callback_query(F.data == "menu:help")
async def menu_help(callback: CallbackQuery, lang: str) -> None:
    await callback.message.edit_text(t("help", lang), reply_markup=info_menu(lang))
    await callback.answer()


@router.callback_query(F.data == "menu:about")
async def menu_about(callback: CallbackQuery, lang: str) -> None:
    await callback.message.edit_text(t("about", lang, version=VERSION), reply_markup=info_menu(lang))
    await callback.answer()


@router.callback_query(F.data == "menu:terms")
async def menu_terms(callback: CallbackQuery, lang: str) -> None:
    await callback.message.edit_text(t("terms", lang), reply_markup=info_menu(lang))
    await callback.answer()


@router.callback_query(F.data == "menu:privacy")
async def menu_privacy(callback: CallbackQuery, lang: str) -> None:
    await callback.message.edit_text(t("privacy", lang), reply_markup=info_menu(lang))
    await callback.answer()


@router.callback_query(F.data.startswith("lang:"))
async def cb_language(callback: CallbackQuery, lang: str) -> None:
    parts = callback.data.split(":")
    if parts[1] == "noop":
        await callback.answer()
        return
    if parts[1] == "set":
        code = parts[2]
        await db.set_lang(callback.from_user.id, code)
        await callback.message.edit_text(t("lang_saved", code, lang_name=native_name(code)), reply_markup=main_menu(code))
        await callback.answer()
        return
    page = int(parts[1])
    await callback.message.edit_text(t("lang_header", lang), reply_markup=langs(lang, page))
    await callback.answer()
