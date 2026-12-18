from __future__ import annotations

import io
import json
import logging
from typing import Any, Dict

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from .. import database as db
from ..config import config
from ..texts import t
from ..utils import is_admin

log = logging.getLogger(__name__)
router = Router(name="backup")


async def build_backup_file() -> tuple[BufferedInputFile, int]:
    payload = await db.dump_all()
    raw = json.dumps(payload, ensure_ascii=False, indent=1).encode("utf-8")
    name = "backup_" + payload["created_at"].replace(":", "-").split(".")[0] + ".json"
    return BufferedInputFile(raw, filename=name), len(raw)


async def send_backup(bot: Bot, source: str = "manual") -> Dict[str, Any]:
    result: Dict[str, Any] = {"ok": False, "error": ""}
    try:
        file, size = await build_backup_file()
        caption = (
            f"💾 <b>Backup</b> ({source})\n"
            f"users: {await db.count_users()} | sessions: {await db.count_sessions()}\n"
            f"Restore ke liye is file ko reply karke /restore bhejo."
        )
        sent = await bot.send_document(config.primary_admin, file, caption=caption)
        await db.save_backup_meta(sent.chat.id, sent.message_id, size)

        settings = await db.get_settings()
        channel = settings.get("backup_channel") or config.backup_channel
        if channel:
            try:
                await bot.send_document(channel, BufferedInputFile(file.data, filename=file.filename), caption=caption)
            except Exception as error:
                log.warning("Channel backup failed: %s", error)

        result["ok"] = True
    except Exception as error:
        log.exception("Backup failed")
        result["error"] = str(error)[:200]
    return result


@router.message(Command("backup"))
async def cmd_backup(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await message.answer(t("admin_only"))
        return
    status = await message.answer(t("backup_started"))
    result = await send_backup(message.bot, "manual")
    if result["ok"]:
        await status.edit_text(t("backup_done"))
    else:
        await status.edit_text(t("backup_failed", error=result["error"]))


@router.message(Command("restore"))
async def cmd_restore(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        await message.answer(t("admin_only"))
        return

    target = message.reply_to_message
    if not target or not target.document:
        await message.answer(t("restore_ask"))
        return

    status = await message.answer(t("restore_running"))
    try:
        buffer = io.BytesIO()
        await message.bot.download(target.document, destination=buffer)
        payload = json.loads(buffer.getvalue().decode("utf-8"))
        if "data" not in payload:
            raise ValueError("Invalid backup file")
        report = await db.restore_all(payload)
    except Exception as error:
        log.exception("Restore failed")
        await status.edit_text(t("restore_failed", error=str(error)[:200]))
        return

    await state.clear()
    await status.edit_text(t("restore_done", **report))


async def auto_restore(bot: Bot) -> None:
    if not config.auto_restore:
        return
    if await db.count_sessions() > 0:
        return
    meta = await db.last_backup()
    if not meta:
        return
    try:
        message = await bot.forward_message(config.primary_admin, meta["chat_id"], meta["message_id"])
        if not message.document:
            return
        buffer = io.BytesIO()
        await bot.download(message.document, destination=buffer)
        payload = json.loads(buffer.getvalue().decode("utf-8"))
        report = await db.restore_all(payload)
        await bot.send_message(
            config.primary_admin,
            "♻️ Auto-restore ho gaya (DB khali thi).\n" + json.dumps(report, ensure_ascii=False),
        )
    except Exception as error:
        log.warning("Auto restore failed: %s", error)


@router.callback_query(F.data == "adm:backup")
async def cb_backup(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer(t("admin_only"), show_alert=True)
        return
    await callback.answer()
    await callback.message.answer(t("backup_started"))
    result = await send_backup(callback.bot, "manual")
    await callback.message.answer(t("backup_done") if result["ok"] else t("backup_failed", error=result["error"]))
