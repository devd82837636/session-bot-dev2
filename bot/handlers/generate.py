from __future__ import annotations

import asyncio
import html
import re
import time
from typing import Any, Dict

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from .. import database as db
from .. import db_extra as dbx
from ..i18n import t
from ..keyboards import after_session, cancel_kb, main_menu, otp_kb, session_types
from ..session_gen import manager
from ..session_gen.pyro_gen import PyroGen
from ..session_gen.telethon_gen import TelethonGen
from ..session_gen.validate import validate
from ..texts_helpers import mmss
from ..utils import typing

router = Router(name="generate")

HASH_RE = re.compile(r"^[a-fA-F0-9]{32}$")
PHONE_RE = re.compile(r"^\+\d{6,16}$")

LABELS = {"telethon": "Telethon", "pyrogram2": "Pyrogram v2", "pyrogram1": "Pyrogram v1"}
RETRYABLE = {"PhoneCodeInvalid", "PhoneCodeInvalidError", "PasswordHashInvalid", "PasswordHashInvalidError"}
EXPIRED = {"PhoneCodeExpired", "PhoneCodeExpiredError"}
OTP_TTL = 300

WATCH: Dict[int, asyncio.Task] = {}


class Gen(StatesGroup):
    api_id = State()
    api_hash = State()
    phone = State()
    otp = State()
    password = State()


def _build(session_type: str, api_id: int, api_hash: str) -> Any:
    return TelethonGen(api_id, api_hash) if session_type == "telethon" else PyroGen(api_id, api_hash)


def _friendly(error: Exception, lang: str) -> str:
    name = type(error).__name__
    mapping = {
        "PhoneCodeInvalid": "err_code",
        "PhoneCodeInvalidError": "err_code",
        "PhoneCodeExpired": "err_code_expired",
        "PhoneCodeExpiredError": "err_code_expired",
        "PasswordHashInvalid": "err_2fa",
        "PasswordHashInvalidError": "err_2fa",
        "PhoneNumberInvalid": "err_phone",
        "PhoneNumberInvalidError": "err_phone",
        "ApiIdInvalid": "bad_api_id",
        "ApiIdInvalidError": "bad_api_id",
        "TimeoutError": "err_timeout",
    }
    if name in mapping:
        return t(mapping[name], lang)
    if "Flood" in name:
        seconds = getattr(error, "seconds", None) or getattr(error, "value", 30)
        return t("err_flood", lang, seconds=seconds)
    return t("err_generic", lang, error=html.escape(str(error))[:220])


def _cancel_watch(user_id: int) -> None:
    task = WATCH.pop(user_id, None)
    if task and not task.done():
        task.cancel()


async def _watch_otp(bot, user_id: int, phone: str, chat_id: int, lang: str) -> None:
    await asyncio.sleep(OTP_TTL)
    client = manager.get(user_id)
    if client is None:
        return
    try:
        await client.resend_code(phone)
    except Exception:
        return
    try:
        await bot.send_message(chat_id, t("err_code_expired", lang), reply_markup=otp_kb(lang))
    except Exception:
        pass


async def _deliver(message: Message, state: FSMContext, client: Any, lang: str) -> None:
    user_id = message.from_user.id
    data = await state.get_data()
    session_type = data.get("session_type", "telethon")

    try:
        strings = await client.session_string()
    except Exception as error:
        _cancel_watch(user_id)
        await manager.drop(user_id)
        await state.clear()
        await db.inc_fail(user_id)
        await message.answer(_friendly(error, lang), reply_markup=main_menu(lang))
        return

    string = strings.get(session_type) or next(iter(strings.values()))
    _cancel_watch(user_id)
    await manager.drop(user_id)
    await state.clear()
    await db.reset_fail(user_id)

    await typing(message.bot, message.chat.id)
    account = await validate(session_type, string, int(data["api_id"]), data["api_hash"])
    if account:
        await message.answer(t("live_check_ok", lang, account=html.escape(account)))

    text = t("session_done", lang, label=LABELS.get(session_type, session_type), session=html.escape(string))
    if not account:
        text = t("session_unverified", lang) + "\n\n" + text

    try:
        session_id = await db.save_session(
            user_id=user_id,
            api_id=int(data["api_id"]),
            api_hash=data["api_hash"],
            session_type=session_type,
            session_string=string,
            phone=data.get("phone", ""),
        )
    except Exception:
        await message.answer(text)
        await message.answer(t("err_save", lang))
        return

    await message.answer(text, reply_markup=after_session(lang, session_id))

    await dbx.set_health(session_id, bool(account))
    await dbx.log_event("generate", user_id, session_type)


@router.callback_query(F.data == "gen:start")
async def choose_type(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.clear()
    _cancel_watch(callback.from_user.id)
    await manager.drop(callback.from_user.id)
    await callback.message.edit_text(t("choose_type", lang), reply_markup=session_types(lang))
    await callback.answer()


@router.callback_query(F.data == "gen:cancel")
async def cancel_flow(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.clear()
    _cancel_watch(callback.from_user.id)
    await manager.drop(callback.from_user.id)
    await callback.message.edit_text(t("cancelled", lang), reply_markup=main_menu(lang))
    await callback.answer()


@router.callback_query(F.data == "gen:resend")
async def resend_otp(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    data = await state.get_data()
    client = manager.get(callback.from_user.id)
    if client is None or not data.get("phone"):
        await callback.answer(t("session_expired", lang), show_alert=True)
        return
    try:
        new_hash = await client.resend_code(data["phone"])
    except Exception as error:
        await callback.answer(_friendly(error, lang)[:190], show_alert=True)
        return
    await state.update_data(code_hash=new_hash, otp_at=int(time.time()))
    _cancel_watch(callback.from_user.id)
    WATCH[callback.from_user.id] = asyncio.create_task(
        _watch_otp(callback.bot, callback.from_user.id, data["phone"], callback.message.chat.id, lang)
    )
    await callback.message.edit_text(t("ask_otp", lang, time=mmss(OTP_TTL)), reply_markup=otp_kb(lang))
    await callback.answer()


@router.callback_query(F.data.startswith("gen:type:"))
async def type_chosen(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    session_type = callback.data.split(":")[-1]
    if session_type not in LABELS:
        await callback.answer("—")
        return
    await state.update_data(session_type=session_type)
    await state.set_state(Gen.api_id)
    await callback.message.edit_text(t("ask_api_id", lang), reply_markup=cancel_kb(lang))
    await callback.answer()


@router.message(Gen.api_id)
async def step_api_id(message: Message, state: FSMContext, lang: str) -> None:
    raw = (message.text or "").strip()
    if not raw.isdigit() or not 1 <= int(raw) <= 10**11:
        await message.answer(t("bad_api_id", lang), reply_markup=cancel_kb(lang))
        return
    await state.update_data(api_id=int(raw))
    await state.set_state(Gen.api_hash)
    await message.answer(t("ask_api_hash", lang), reply_markup=cancel_kb(lang))


@router.message(Gen.api_hash)
async def step_api_hash(message: Message, state: FSMContext, lang: str) -> None:
    raw = (message.text or "").strip()
    if not HASH_RE.match(raw):
        await message.answer(t("bad_api_hash", lang), reply_markup=cancel_kb(lang))
        return
    await state.update_data(api_hash=raw.lower())
    await state.set_state(Gen.phone)
    await message.answer(t("ask_phone", lang), reply_markup=cancel_kb(lang))


@router.message(Gen.phone)
async def step_phone(message: Message, state: FSMContext, lang: str) -> None:
    phone = re.sub(r"[\s\-()]", "", (message.text or "").strip())
    if not PHONE_RE.match(phone):
        await message.answer(t("bad_phone", lang), reply_markup=cancel_kb(lang))
        return

    data = await state.get_data()
    client = _build(data["session_type"], data["api_id"], data["api_hash"])
    await manager.put(message.from_user.id, client)
    status = await message.answer(t("sending_code", lang))

    try:
        code_hash = await client.send_code(phone)
    except Exception as error:
        await manager.drop(message.from_user.id)
        await state.clear()
        await db.inc_fail(message.from_user.id)
        await status.edit_text(_friendly(error, lang), reply_markup=main_menu(lang))
        return

    await state.update_data(phone=phone, code_hash=code_hash, otp_at=int(time.time()))
    await state.set_state(Gen.otp)
    await status.edit_text(t("ask_otp", lang, time=mmss(OTP_TTL)), reply_markup=otp_kb(lang))
    _cancel_watch(message.from_user.id)
    WATCH[message.from_user.id] = asyncio.create_task(
        _watch_otp(message.bot, message.from_user.id, phone, message.chat.id, lang)
    )


@router.message(Gen.otp)
async def step_otp(message: Message, state: FSMContext, lang: str) -> None:
    code = re.sub(r"\s", "", message.text or "")
    if not code.isdigit():
        await message.answer(t("bad_otp", lang), reply_markup=cancel_kb(lang))
        return

    client = manager.get(message.from_user.id)
    if client is None:
        await state.clear()
        await message.answer(t("session_expired", lang), reply_markup=main_menu(lang))
        return
    manager.touch(message.from_user.id)

    data = await state.get_data()
    await typing(message.bot, message.chat.id)
    status = await message.answer(t("verifying", lang))

    try:
        result = await client.sign_in(data["phone"], code, data["code_hash"])
    except Exception as error:
        name = type(error).__name__
        if name in RETRYABLE:
            await status.edit_text(_friendly(error, lang), reply_markup=cancel_kb(lang))
            return
        if name in EXPIRED:
            try:
                new_hash = await client.resend_code(data["phone"])
                await state.update_data(code_hash=new_hash, otp_at=int(time.time()))
                await status.edit_text(t("err_code_expired", lang), reply_markup=otp_kb(lang))
                return
            except Exception:
                pass
        _cancel_watch(message.from_user.id)
        await manager.drop(message.from_user.id)
        await state.clear()
        await db.inc_fail(message.from_user.id)
        await status.edit_text(_friendly(error, lang), reply_markup=main_menu(lang))
        return

    if result == "2fa":
        await state.set_state(Gen.password)
        await status.edit_text(t("ask_password", lang), reply_markup=cancel_kb(lang))
        return

    await _deliver(status, state, client, lang)


@router.message(Gen.password)
async def step_password(message: Message, state: FSMContext, lang: str) -> None:
    password = (message.text or "").strip()
    if not password:
        await message.answer(t("ask_password", lang), reply_markup=cancel_kb(lang))
        return

    client = manager.get(message.from_user.id)
    if client is None:
        await state.clear()
        await message.answer(t("session_expired", lang), reply_markup=main_menu(lang))
        return
    manager.touch(message.from_user.id)

    await typing(message.bot, message.chat.id)
    status = await message.answer(t("verifying", lang))
    try:
        await client.sign_in_password(password)
    except Exception as error:
        if type(error).__name__ in RETRYABLE:
            await status.edit_text(_friendly(error, lang), reply_markup=cancel_kb(lang))
            return
        _cancel_watch(message.from_user.id)
        await manager.drop(message.from_user.id)
        await state.clear()
        await db.inc_fail(message.from_user.id)
        await status.edit_text(_friendly(error, lang), reply_markup=main_menu(lang))
        return

    await _deliver(status, state, client, lang)
