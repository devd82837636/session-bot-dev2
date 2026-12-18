from __future__ import annotations

import html
import re
from typing import Any

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from .. import database as db
from ..keyboards import after_session, cancel_kb, main_menu, session_types
from ..session_gen import manager
from ..session_gen.pyro_gen import PyroGen
from ..session_gen.telethon_gen import TelethonGen
from ..texts import t

router = Router(name="generate")

HASH_RE = re.compile(r"^[a-fA-F0-9]{32}$")
PHONE_RE = re.compile(r"^\+\d{6,16}$")

LABELS = {"telethon": "Telethon", "pyrogram2": "Pyrogram v2", "pyrogram1": "Pyrogram v1"}

RETRYABLE = {"PhoneCodeInvalid", "PhoneCodeInvalidError", "PasswordHashInvalid", "PasswordHashInvalidError"}
EXPIRED = {"PhoneCodeExpired", "PhoneCodeExpiredError"}


class Gen(StatesGroup):
    api_id = State()
    api_hash = State()
    phone = State()
    otp = State()
    password = State()


def _build(session_type: str, api_id: int, api_hash: str) -> Any:
    if session_type == "telethon":
        return TelethonGen(api_id, api_hash)
    return PyroGen(api_id, api_hash)


def _friendly(error: Exception) -> str:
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
        return t(mapping[name])
    if "Flood" in name:
        seconds = getattr(error, "seconds", None) or getattr(error, "value", 30)
        return t("err_flood", seconds=seconds)
    return t("err_generic", error=html.escape(str(error))[:220])


async def _deliver(message: Message, state: FSMContext, client: Any) -> None:
    user_id = message.from_user.id
    data = await state.get_data()
    session_type = data.get("session_type", "telethon")

    try:
        strings = await client.session_string()
    except Exception as error:
        await manager.drop(user_id)
        await state.clear()
        await message.answer(_friendly(error), reply_markup=main_menu())
        return

    string = strings.get(session_type) or next(iter(strings.values()))
    await manager.drop(user_id)
    await state.clear()

    await message.answer(
        t("session_done", label=LABELS.get(session_type, session_type), session=html.escape(string)),
        reply_markup=after_session(),
    )

    try:
        await db.save_session(
            user_id=user_id,
            api_id=int(data["api_id"]),
            api_hash=data["api_hash"],
            session_type=session_type,
            session_string=string,
            phone=data.get("phone", ""),
        )
    except Exception:
        await message.answer(t("err_save"))


@router.callback_query(F.data == "gen:start")
async def choose_type(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await manager.drop(callback.from_user.id)
    await callback.message.edit_text(t("choose_type"), reply_markup=session_types())
    await callback.answer()


@router.callback_query(F.data == "gen:cancel")
async def cancel_flow(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await manager.drop(callback.from_user.id)
    await callback.message.edit_text(t("cancelled"), reply_markup=main_menu())
    await callback.answer()


@router.callback_query(F.data.startswith("gen:type:"))
async def type_chosen(callback: CallbackQuery, state: FSMContext) -> None:
    session_type = callback.data.split(":")[-1]
    if session_type not in LABELS:
        await callback.answer("Unknown type")
        return
    await state.update_data(session_type=session_type)
    await state.set_state(Gen.api_id)
    await callback.message.edit_text(t("ask_api_id"), reply_markup=cancel_kb())
    await callback.answer()


@router.message(Gen.api_id)
async def step_api_id(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    if not raw.isdigit() or not 1 <= int(raw) <= 10**11:
        await message.answer(t("bad_api_id"), reply_markup=cancel_kb())
        return
    await state.update_data(api_id=int(raw))
    await state.set_state(Gen.api_hash)
    await message.answer(t("ask_api_hash"), reply_markup=cancel_kb())


@router.message(Gen.api_hash)
async def step_api_hash(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    if not HASH_RE.match(raw):
        await message.answer(t("bad_api_hash"), reply_markup=cancel_kb())
        return
    await state.update_data(api_hash=raw.lower())
    await state.set_state(Gen.phone)
    await message.answer(t("ask_phone"), reply_markup=cancel_kb())


@router.message(Gen.phone)
async def step_phone(message: Message, state: FSMContext) -> None:
    phone = re.sub(r"[\s\-()]", "", (message.text or "").strip())
    if not PHONE_RE.match(phone):
        await message.answer(t("bad_phone"), reply_markup=cancel_kb())
        return

    data = await state.get_data()
    client = _build(data["session_type"], data["api_id"], data["api_hash"])
    await manager.put(message.from_user.id, client)
    status = await message.answer(t("sending_code"))

    try:
        code_hash = await client.send_code(phone)
    except Exception as error:
        await manager.drop(message.from_user.id)
        await state.clear()
        await status.edit_text(_friendly(error), reply_markup=main_menu())
        return

    await state.update_data(phone=phone, code_hash=code_hash)
    await state.set_state(Gen.otp)
    await status.edit_text(t("ask_otp"), reply_markup=cancel_kb())


@router.message(Gen.otp)
async def step_otp(message: Message, state: FSMContext) -> None:
    code = re.sub(r"\s", "", message.text or "")
    if not code.isdigit():
        await message.answer(t("bad_otp"), reply_markup=cancel_kb())
        return

    client = manager.get(message.from_user.id)
    if client is None:
        await state.clear()
        await message.answer(t("session_expired"), reply_markup=main_menu())
        return
    manager.touch(message.from_user.id)

    data = await state.get_data()
    status = await message.answer(t("verifying"))
    try:
        result = await client.sign_in(data["phone"], code, data["code_hash"])
    except Exception as error:
        name = type(error).__name__
        if name in RETRYABLE:
            await status.edit_text(_friendly(error), reply_markup=cancel_kb())
            return
        if name in EXPIRED:
            try:
                new_hash = await client.resend_code(data["phone"])
                await state.update_data(code_hash=new_hash)
                await status.edit_text(t("err_code_expired"), reply_markup=cancel_kb())
                return
            except Exception:
                pass
        await manager.drop(message.from_user.id)
        await state.clear()
        await status.edit_text(_friendly(error), reply_markup=main_menu())
        return

    if result == "2fa":
        await state.set_state(Gen.password)
        await status.edit_text(t("ask_password"), reply_markup=cancel_kb())
        return

    await _deliver(status, state, client)


@router.message(Gen.password)
async def step_password(message: Message, state: FSMContext) -> None:
    password = (message.text or "").strip()
    if not password:
        await message.answer(t("ask_password"), reply_markup=cancel_kb())
        return

    client = manager.get(message.from_user.id)
    if client is None:
        await state.clear()
        await message.answer(t("session_expired"), reply_markup=main_menu())
        return
    manager.touch(message.from_user.id)

    status = await message.answer(t("verifying"))
    try:
        await client.sign_in_password(password)
    except Exception as error:
        name = type(error).__name__
        if name in RETRYABLE:
            await status.edit_text(_friendly(error), reply_markup=cancel_kb())
            return
        await manager.drop(message.from_user.id)
        await state.clear()
        await status.edit_text(_friendly(error), reply_markup=main_menu())
        return

    await _deliver(status, state, client)
