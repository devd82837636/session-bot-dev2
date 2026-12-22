from __future__ import annotations

import asyncio

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, Message

from .. import database as db
from .. import db_extra as dbx
from ..i18n import t
from ..keyboards import confirm_kb
from ..session_gen.validate import validate_info
from ..utils import is_owner

router = Router(name="owner_tools")


@router.message(Command("validateall"))
async def cmd_validateall(message: Message, lang: str) -> None:
    if not await is_owner(message.from_user.id):
        await message.answer("⛔ owner only")
        return

    sessions = await dbx.all_sessions(200, unverified_only=True)
    if not sessions:
        await message.answer("Sab sessions already verified hain.")
        return

    status = await message.answer(f"⏳ checking {len(sessions)}...")
    alive = dead = 0
    for index, doc in enumerate(sessions, 1):
        info = await validate_info(doc["session_type"], doc["session_string"], doc["api_id"], doc["api_hash"])
        await dbx.set_health(str(doc["_id"]), bool(info["ok"]))
        alive += 1 if info["ok"] else 0
        dead += 0 if info["ok"] else 1
        if index % 10 == 0:
            try:
                await status.edit_text(f"⏳ {index}/{len(sessions)} · alive {alive} · dead {dead}")
            except Exception:
                pass
        await asyncio.sleep(0.5)

    await status.edit_text(f"✅ done · alive {alive} · dead {dead}\n\n/purgedead se dead hata sakte ho.")


@router.message(Command("purgedead"))
async def cmd_purgedead(message: Message, lang: str) -> None:
    if not await is_owner(message.from_user.id):
        await message.answer("⛔ owner only")
        return
    count = await dbx.count_unverified()
    if count == 0:
        await message.answer("Koi unverified session nahi.")
        return
    await message.answer(f"{count} unverified sessions delete karein?", reply_markup=confirm_kb("purge", "go"))


@router.message(Command("changelog"))
async def cmd_changelog(message: Message, command: CommandObject, bot: Bot) -> None:
    if not await is_owner(message.from_user.id):
        await message.answer("⛔ owner only")
        return
    text = (command.args or "").strip()
    if not text:
        await message.answer("Usage: /changelog &lt;text&gt;")
        return

    users = await db.all_user_ids()
    status = await message.answer(f"⏳ changelog: 0/{len(users)}")
    ok = 0
    for index, user_id in enumerate(users, 1):
        try:
            await bot.send_message(user_id, f"🆕 <b>Update</b>\n\n{text}")
            ok += 1
        except Exception:
            pass
        if index % 25 == 0:
            try:
                await status.edit_text(f"⏳ changelog: {index}/{len(users)} · sent {ok}")
            except Exception:
                pass
        await asyncio.sleep(0.05)
    await status.edit_text(f"✅ sent to {ok}/{len(users)}")


@router.callback_query(F.data == "cfm:purge:go")
async def cb_purge(callback: CallbackQuery) -> None:
    if not await is_owner(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    count = await dbx.purge_unverified()
    await callback.answer(f"deleted {count}")
    await callback.message.edit_text(f"✅ {count} dead sessions delete.")
