from __future__ import annotations

import asyncio
import base64
import html
import re
import struct
import time
from typing import Dict

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from ..i18n import t
from ..keyboards import cancel_kb, main_menu, tool_types
from ..session_gen.validate import validate_info
from ..utils import typing

router = Router(name="tools")

HASH_RE = re.compile(r"^[a-fA-F0-9]{32}$")
V1 = ">B?256sI?"
V2 = ">BI?256sQ?"
COOLDOWN: Dict[int, float] = {}
COOLDOWN_SEC = 20


class Tools(StatesGroup):
    check_type = State()
    check_string = State()
    check_api_id = State()
    check_api_hash = State()
    conv_string = State()
    conv_target = State()


def _limited(user_id: int) -> bool:
    last = COOLDOWN.get(user_id, 0)
    if time.time() - last < COOLDOWN_SEC:
        return True
    COOLDOWN[user_id] = time.time()
    return False


def _decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value.strip() + "=" * (-len(value.strip()) % 4))


def _parse(value: str) -> dict:
    raw = _decode(value)
    if len(raw) == 263:
        dc_id, test_mode, auth_key, api_id, is_bot = struct.unpack(V1, raw)
        return {"ver": 1, "dc_id": dc_id, "test": test_mode, "key": auth_key, "api_id": api_id, "bot": is_bot, "user_id": 0}
    if len(raw) == 271:
        dc_id, api_id, test_mode, auth_key, user_id, is_bot = struct.unpack(V2, raw)
        return {"ver": 2, "dc_id": dc_id, "test": test_mode, "key": auth_key, "api_id": api_id, "bot": is_bot, "user_id": user_id}
    raise ValueError(f"unknown length {len(raw)}")


def _build(parsed: dict, target: str) -> str:
    if target == "pyrogram2":
        packed = struct.pack(V2, parsed["dc_id"], parsed["api_id"], parsed["test"], parsed["key"], parsed["user_id"], parsed["bot"])
    else:
        packed = struct.pack(V1, parsed["dc_id"], parsed["test"], parsed["key"], parsed["api_id"], parsed["bot"])
    return base64.urlsafe_b64encode(packed).decode().rstrip("=")


# ------------------------------------------------------------------ check


@router.message(F.text == "/check")
async def cmd_check(message: Message, state: FSMContext, lang: str) -> None:
    if _limited(message.from_user.id):
        await message.answer(t("rate_limited", lang))
        return
    await state.set_state(Tools.check_type)
    await message.answer(t("check_ask_type", lang), reply_markup=tool_types("chk", lang))


@router.callback_query(F.data.startswith("chk:"))
async def check_type(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.update_data(session_type=callback.data.split(":")[1])
    await state.set_state(Tools.check_string)
    await callback.message.edit_text(t("check_ask_string", lang), reply_markup=cancel_kb(lang))
    await callback.answer()


@router.message(Tools.check_string)
async def check_string(message: Message, state: FSMContext, lang: str) -> None:
    value = (message.text or "").strip()
    if len(value) < 100:
        await message.answer(t("check_bad", lang), reply_markup=cancel_kb(lang))
        return
    await state.update_data(session=value)
    await state.set_state(Tools.check_api_id)
    await message.answer(t("check_ask_api_id", lang), reply_markup=cancel_kb(lang))


@router.message(Tools.check_api_id)
async def check_api_id(message: Message, state: FSMContext, lang: str) -> None:
    raw = (message.text or "").strip()
    if not raw.isdigit():
        await message.answer(t("bad_api_id", lang), reply_markup=cancel_kb(lang))
        return
    await state.update_data(api_id=int(raw))
    await state.set_state(Tools.check_api_hash)
    await message.answer(t("check_ask_api_hash", lang), reply_markup=cancel_kb(lang))


@router.message(Tools.check_api_hash)
async def check_api_hash(message: Message, state: FSMContext, lang: str) -> None:
    raw = (message.text or "").strip()
    if not HASH_RE.match(raw):
        await message.answer(t("bad_api_hash", lang), reply_markup=cancel_kb(lang))
        return

    data = await state.get_data()
    await state.clear()
    status = await message.answer(t("check_running", lang))
    await typing(message.bot, message.chat.id)

    info = await validate_info(data["session_type"], data["session"], data["api_id"], raw.lower())
    if not info["ok"]:
        await status.edit_text(t("check_invalid", lang), reply_markup=main_menu(lang))
        return

    await status.edit_text(
        t(
            "check_valid",
            lang,
            account=html.escape(info["username"] or info["name"] or str(info["user_id"])),
            user_id=info["user_id"],
            dc_id=info["dc_id"] if info["dc_id"] is not None else "—",
            kind=data["session_type"],
        ),
        reply_markup=main_menu(lang),
    )


# ---------------------------------------------------------------- convert


@router.message(F.text == "/convert")
async def cmd_convert(message: Message, state: FSMContext, lang: str) -> None:
    if _limited(message.from_user.id):
        await message.answer(t("rate_limited", lang))
        return
    await state.set_state(Tools.conv_string)
    await message.answer(t("convert_ask_string", lang), reply_markup=cancel_kb(lang))


@router.message(Tools.conv_string)
async def conv_string(message: Message, state: FSMContext, lang: str) -> None:
    value = (message.text or "").strip()
    try:
        parsed = _parse(value)
    except Exception:
        await message.answer(t("convert_bad", lang), reply_markup=cancel_kb(lang))
        return
    await state.update_data(parsed=parsed)
    await state.set_state(Tools.conv_target)
    await message.answer(t("convert_ask_target", lang), reply_markup=tool_types("cnv", lang))


@router.callback_query(F.data.startswith("cnv:"))
async def conv_target(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    data = await state.get_data()
    parsed = data.get("parsed")
    if not parsed:
        await callback.answer(t("session_expired", lang), show_alert=True)
        return
    target = callback.data.split(":")[1]
    await state.clear()

    result = _build(parsed, target)
    note = ""
    if target == "pyrogram2" and not parsed["user_id"]:
        note = "\n\n⚠️ user_id unknown tha, 0 daala hai. Auth chalega, sirf peer cache reset rahega."

    await callback.message.edit_text(
        t("convert_done", lang, target=target, session=html.escape(result)) + note,
        reply_markup=main_menu(lang),
    )
    await callback.answer()
