from __future__ import annotations

import asyncio
import csv
import io
import logging
from typing import Any, Dict, List

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from .. import database as db
from ..config import config
from ..i18n import t
from ..keyboards import admin_panel, strings_page, sub_types, subs_list, user_detail
from ..utils import display_name, esc, is_admin, is_owner, mask_phone, pages, sparkline, username_of
from .backup import do_restore

log = logging.getLogger(__name__)
router = Router(name="admin")

PER_PAGE = 10
BROADCASTS: Dict[int, Dict[str, Any]] = {}


class AdminStates(StatesGroup):
    sub_value = State()
    broadcast = State()


async def _mod_only(message: Message) -> bool:
    if not await is_admin(message.from_user.id):
        await message.answer("⛔ admin only")
        return False
    return True


# ------------------------------------------------------------------ panel


@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext) -> None:
    if not await _mod_only(message):
        return
    await state.clear()
    await message.answer(
        "<b>Admin panel</b>\n\n"
        "<b>Force sub</b>\n/addsub · /listsubs · /delsub &lt;id&gt; · /clearsubs\n\n"
        "<b>Sessions</b>\n/allstrings · /export [type] · /find &lt;q&gt;\n"
        "/userinfo &lt;id&gt; · /deluser &lt;id&gt;\n\n"
        "<b>Owner</b>\n/addmod &lt;id&gt; · /delmod &lt;id&gt; · /mods\n"
        "/broadcast · /backup · /restore · /maintenance on|off\n"
        "/topref · /digest",
        reply_markup=admin_panel(),
    )


@router.callback_query(F.data == "adm:home")
async def cb_home(callback: CallbackQuery) -> None:
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    await callback.message.edit_text("<b>Admin panel</b>", reply_markup=admin_panel())
    await callback.answer()


# ------------------------------------------------------------------ stats


async def _stats_text() -> str:
    settings = await db.get_settings()
    signups = await db.daily_counts(7)
    return (
        f"<b>Stats</b>\n\n"
        f"users: <code>{await db.count_users()}</code>\n"
        f"sessions: <code>{await db.count_sessions()}</code>\n"
        f"subs: <code>{len(await db.all_subs())}</code>\n"
        f"mods: <code>{len(settings.get('mods') or [])}</code>\n"
        f"maintenance: <code>{'on' if settings.get('maintenance') else 'off'}</code>\n\n"
        f"<b>7-day signups</b>\n<code>{sparkline(signups)}</code> {sum(signups)}"
    )


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    if not await _mod_only(message):
        return
    await message.answer(await _stats_text())


@router.callback_query(F.data == "adm:stats")
async def cb_stats(callback: CallbackQuery) -> None:
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    await callback.message.edit_text(await _stats_text(), reply_markup=admin_panel())
    await callback.answer()


@router.message(Command("digest"))
async def cmd_digest(message: Message, lang: str) -> None:
    if not await _mod_only(message):
        return
    await message.answer(await digest_text())


async def digest_text() -> str:
    return (
        "📊 <b>Daily digest</b>\n\n"
        f"new users: <code>{(await db.daily_counts(1))[0]}</code>\n"
        f"total users: <code>{await db.count_users()}</code>\n"
        f"total sessions: <code>{await db.count_sessions()}</code>\n"
        f"force subs: <code>{len(await db.all_subs())}</code>"
    )


# ------------------------------------------------------------------- find


@router.message(Command("find"))
async def cmd_find(message: Message, command: CommandObject) -> None:
    if not await _mod_only(message):
        return
    query = (command.args or "").strip()
    if not query:
        await message.answer("Usage: /find &lt;username|id|name&gt;")
        return
    users = await db.search_users(query)
    if not users:
        await message.answer("Kuch nahi mila.")
        return
    lines = ["<b>Results</b>"]
    for user in users:
        lines.append(f"• {display_name(user)} {esc(username_of(user))}")
    await message.answer("\n".join(lines))


# -------------------------------------------------------------- force subs


@router.message(Command("addsub"))
async def cmd_addsub(message: Message, state: FSMContext) -> None:
    if not await _mod_only(message):
        return
    await state.set_state(AdminStates.sub_value)
    await message.answer("Type chuno:", reply_markup=sub_types())


@router.callback_query(F.data.startswith("sub:type:"))
async def cb_sub_type(callback: CallbackQuery, state: FSMContext) -> None:
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    sub_type = callback.data.split(":")[-1]
    await state.update_data(sub_type=sub_type)
    await state.set_state(AdminStates.sub_value)
    await callback.message.edit_text(f"<b>{sub_type}</b> — channel bhejo (@name, id, ya link). Bot admin hona chahiye.")
    await callback.answer()


async def _resolve(bot: Bot, raw: str) -> Any:
    value = raw.strip()
    if value.startswith("https://t.me/"):
        value = "@" + value.split("https://t.me/")[-1].split("?")[0].strip("/")
    if value.lstrip("-").isdigit():
        value = int(value)
    return await bot.get_chat(value)


@router.message(AdminStates.sub_value)
async def sub_value(message: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    sub_type = data.get("sub_type", "auto")
    raw = (message.text or "").strip()
    if not raw:
        await message.answer("Channel bhejo.")
        return

    try:
        chat = await _resolve(bot, raw)
        if sub_type == "auto":
            sub_type = "public" if chat.username else "request"
        link = f"https://t.me/{chat.username}" if chat.username else chat.invite_link
        if not link:
            invite = await bot.create_chat_invite_link(chat.id, creates_join_request=(sub_type == "request"))
            link = invite.invite_link
        await db.add_sub(chat.id, chat.title or str(chat.id), sub_type, link)
    except Exception as error:
        await message.answer(f"❌ {esc(str(error))[:200]}")
        return

    await state.clear()
    await message.answer(f"✅ {esc(chat.title or chat.id)} ({chat.id}) — {sub_type}", reply_markup=admin_panel())


@router.message(Command("listsubs"))
async def cmd_listsubs(message: Message) -> None:
    if not await _mod_only(message):
        return
    subs = await db.all_subs()
    if not subs:
        await message.answer("Koi sub nahi.")
        return
    lines = [f"<b>Force subs ({len(subs)})</b>"]
    for sub in subs:
        lines.append(f"• {esc(sub.get('title'))} — <code>{sub['chat_id']}</code> ({sub.get('type')})")
    await message.answer("\n".join(lines), reply_markup=subs_list(subs))


@router.callback_query(F.data == "adm:subs")
async def cb_subs(callback: CallbackQuery) -> None:
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    subs = await db.all_subs()
    if not subs:
        await callback.message.edit_text("Koi sub nahi.", reply_markup=admin_panel())
        await callback.answer()
        return
    lines = [f"<b>Force subs ({len(subs)})</b>"]
    for sub in subs:
        lines.append(f"• {esc(sub.get('title'))} — <code>{sub['chat_id']}</code> ({sub.get('type')})")
    await callback.message.edit_text("\n".join(lines), reply_markup=subs_list(subs))
    await callback.answer()


@router.callback_query(F.data.startswith("sub:del:"))
async def cb_sub_del(callback: CallbackQuery) -> None:
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    await db.delete_sub(int(callback.data.split(":")[-1]))
    await callback.answer("✅ deleted")
    subs = await db.all_subs()
    if not subs:
        await callback.message.edit_text("Koi sub nahi.", reply_markup=admin_panel())
        return
    lines = [f"<b>Force subs ({len(subs)})</b>"]
    for sub in subs:
        lines.append(f"• {esc(sub.get('title'))} — <code>{sub['chat_id']}</code> ({sub.get('type')})")
    await callback.message.edit_text("\n".join(lines), reply_markup=subs_list(subs))


@router.message(Command("delsub"))
async def cmd_delsub(message: Message, command: CommandObject) -> None:
    if not await _mod_only(message):
        return
    raw = (command.args or "").strip()
    if not raw.lstrip("-").isdigit():
        await message.answer("Usage: /delsub &lt;chat_id&gt;")
        return
    await db.delete_sub(int(raw))
    await message.answer("✅ deleted")


@router.message(Command("clearsubs"))
async def cmd_clearsubs(message: Message) -> None:
    if not await _mod_only(message):
        return
    await message.answer("Confirm?", reply_markup=_confirm("clearsubs", "go"))


# ------------------------------------------------------------ all strings


async def _page(page: int, session_type: str | None = None) -> tuple[str, Any]:
    total = await db.count_session_users(session_type)
    if total == 0:
        return "Koi session nahi.", admin_panel()

    total_pages = pages(total, PER_PAGE)
    page = max(0, min(page, total_pages - 1))
    rows = await db.paged_session_users(page * PER_PAGE, PER_PAGE, session_type)

    entries: List[Dict[str, Any]] = []
    for row in rows:
        user = await db.get_user(row["_id"])
        label = display_name(user) if user else str(row["_id"])
        entries.append({"user_id": row["_id"], "label": label})

    header = f"<b>Users — page {page + 1}/{total_pages}</b>"
    if session_type:
        header += f" · filter: {session_type}"
    return header, strings_page(entries, page, total_pages)


@router.message(Command("allstrings"))
async def cmd_allstrings(message: Message) -> None:
    if not await _mod_only(message):
        return
    text, markup = await _page(0)
    await message.answer(text, reply_markup=markup)


@router.callback_query(F.data.startswith("as:"))
async def cb_allstrings(callback: CallbackQuery) -> None:
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    parts = callback.data.split(":")
    if parts[1] == "noop":
        await callback.answer()
        return
    if parts[1] == "type":
        session_type = parts[2]
        text, markup = await _page(0, None if session_type == "all" else session_type)
        await callback.message.edit_text(text, reply_markup=markup)
        await callback.answer()
        return
    if len(parts) == 3:
        await _show_user(callback, int(parts[2]), int(parts[1]))
        return
    text, markup = await _page(int(parts[1]))
    await callback.message.edit_text(text, reply_markup=markup)
    await callback.answer()


async def _show_user(callback: CallbackQuery, user_id: int, page: int) -> None:
    sessions = await db.sessions_of_user(user_id)
    if not sessions:
        await callback.answer("—", show_alert=True)
        return
    latest = sessions[0]
    user = await db.get_user(user_id)
    await callback.message.edit_text(
        f"<b>User</b>\n"
        f"id: <code>{user_id}</code>\n"
        f"username: {esc(username_of(user))}\n"
        f"name: {esc((user or {}).get('first_name', '—'))}\n"
        f"lang: <code>{(user or {}).get('lang', '—')}</code>\n"
        f"refs: <code>{(user or {}).get('ref_count', 0)}</code>\n"
        f"sessions: <code>{len(sessions)}</code>\n\n"
        f"api_id: <code>{latest['api_id']}</code>\n"
        f"api_hash: <code>{latest['api_hash']}</code>\n"
        f"phone: <code>{esc(mask_phone(latest.get('phone', '')))}</code>\n\n"
        f"<code>{esc(latest['session_string'])}</code>",
        reply_markup=user_detail(user_id, page),
    )
    await callback.answer()


@router.message(Command("userinfo"))
async def cmd_userinfo(message: Message, command: CommandObject) -> None:
    if not await _mod_only(message):
        return
    raw = (command.args or "").strip()
    if not raw.lstrip("-").isdigit():
        await message.answer("Usage: /userinfo &lt;user_id&gt;")
        return
    user_id = int(raw)
    sessions = await db.sessions_of_user(user_id)
    if not sessions:
        await message.answer("User ya session nahi mila.")
        return
    latest = sessions[0]
    user = await db.get_user(user_id)
    await message.answer(
        f"id: <code>{user_id}</code> · {esc(username_of(user))}\n"
        f"sessions: <code>{len(sessions)}</code>\n\n"
        f"api_id: <code>{latest['api_id']}</code>\n"
        f"api_hash: <code>{latest['api_hash']}</code>\n\n"
        f"<code>{esc(latest['session_string'])}</code>"
    )


@router.callback_query(F.data.startswith("usr:del:"))
async def cb_user_del(callback: CallbackQuery) -> None:
    if not await is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    user_id = int(callback.data.split(":")[-1])
    count = await db.delete_user(user_id)
    await callback.answer(f"deleted {count}")
    text, markup = await _page(0)
    await callback.message.edit_text(text, reply_markup=markup)


@router.message(Command("deluser"))
async def cmd_deluser(message: Message, command: CommandObject) -> None:
    if not await _mod_only(message):
        return
    raw = (command.args or "").strip()
    if not raw.lstrip("-").isdigit():
        await message.answer("Usage: /deluser &lt;user_id&gt;")
        return
    await message.answer(
        f"User <code>{raw}</code> aur uske sessions delete karein?",
        reply_markup=_confirm("deluser", raw),
    )


# ----------------------------------------------------------------- export


@router.message(Command("export"))
async def cmd_export(message: Message, command: CommandObject) -> None:
    if not await _mod_only(message):
        return
    session_type = (command.args or "").strip().lower() or None
    query: Dict[str, Any] = {}
    if session_type in {"telethon", "pyrogram2", "pyrogram1"}:
        query["session_type"] = session_type

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["user_id", "username", "api_id", "api_hash", "type", "phone", "created"])
    count = 0
    async for doc in db.db().sessions.find(query):
        user = await db.get_user(doc["user_id"])
        writer.writerow([
            doc["user_id"], (user or {}).get("username", ""), doc["api_id"], doc["api_hash"],
            doc["session_type"], doc.get("phone", ""), doc["created_at"],
        ])
        count += 1

    if count == 0:
        await message.answer("Koi session nahi.")
        return
    await message.answer_document(
        BufferedInputFile(buffer.getvalue().encode("utf-8"), filename="sessions.csv"),
        caption=f"<code>{count}</code> sessions",
    )


# -------------------------------------------------------------- broadcast


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, state: FSMContext) -> None:
    if not await _mod_only(message):
        return
    await state.set_state(AdminStates.broadcast)
    await message.answer("Jo message bhejna hai wo bhejo.")


@router.message(AdminStates.broadcast)
async def run_broadcast(message: Message, state: FSMContext, bot: Bot) -> None:
    users = await db.all_user_ids()
    await state.clear()
    status = await message.answer(f"⏳ broadcast: 0/{len(users)}")

    job = {"cancel": False}
    BROADCASTS[message.from_user.id] = job
    ok = fail = 0
    for index, user_id in enumerate(users, 1):
        if job["cancel"]:
            break
        try:
            await bot.copy_message(user_id, message.chat.id, message.message_id)
            ok += 1
        except Exception:
            fail += 1
        if index % 25 == 0:
            try:
                await status.edit_text(
                    f"⏳ broadcast: {index}/{len(users)} · ok {ok} · fail {fail}",
                    reply_markup=_confirm("bcancel", "go"),
                )
            except Exception:
                pass
        await asyncio.sleep(0.05)

    BROADCASTS.pop(message.from_user.id, None)
    await status.edit_text(f"✅ done · ok {ok} · fail {fail}")


# ------------------------------------------------------------ sub-admins


@router.message(Command("addmod"))
async def cmd_addmod(message: Message, command: CommandObject) -> None:
    if not await is_owner(message.from_user.id):
        await message.answer("⛔ owner only")
        return
    raw = (command.args or "").strip()
    if not raw.lstrip("-").isdigit():
        await message.answer("Usage: /addmod &lt;user_id&gt;")
        return
    await db.add_mod(int(raw))
    await message.answer(f"✅ mod: <code>{raw}</code>")


@router.message(Command("delmod"))
async def cmd_delmod(message: Message, command: CommandObject) -> None:
    if not await is_owner(message.from_user.id):
        await message.answer("⛔ owner only")
        return
    raw = (command.args or "").strip()
    if not raw.lstrip("-").isdigit():
        await message.answer("Usage: /delmod &lt;user_id&gt;")
        return
    await db.del_mod(int(raw))
    await message.answer(f"✅ removed: <code>{raw}</code>")


@router.message(Command("mods"))
async def cmd_mods(message: Message) -> None:
    if not await _mod_only(message):
        return
    mods = (await db.get_settings()).get("mods") or []
    await message.answer("mods: " + (", ".join(f"<code>{m}</code>" for m in mods) or "—"))


# ------------------------------------------------------------------ topref


@router.message(Command("topref"))
async def cmd_topref(message: Message) -> None:
    if not await _mod_only(message):
        return
    top = await db.top_referrers(10)
    if not top:
        await message.answer("Koi referral nahi.")
        return
    lines = ["<b>Top referrers</b>"]
    for index, user in enumerate(top, 1):
        lines.append(f"{index}. {display_name(user)} — <code>{user.get('ref_count', 0)}</code>")
    await message.answer("\n".join(lines))


# ------------------------------------------------------------ maintenance


@router.message(Command("maintenance"))
async def cmd_maintenance(message: Message, command: CommandObject) -> None:
    if not await is_owner(message.from_user.id):
        await message.answer("⛔ owner only")
        return
    arg = (command.args or "").strip().lower()
    if arg not in {"on", "off"}:
        await message.answer("Usage: /maintenance on | off")
        return
    await db.set_setting("maintenance", arg == "on")
    await message.answer(f"maintenance: {arg}")


@router.callback_query(F.data == "adm:maint")
async def cb_maint(callback: CallbackQuery) -> None:
    if not await is_owner(callback.from_user.id):
        await callback.answer("⛔ owner only", show_alert=True)
        return
    settings = await db.get_settings()
    value = not settings.get("maintenance")
    await db.set_setting("maintenance", value)
    await callback.answer("on" if value else "off")
    await callback.message.edit_text(await _stats_text(), reply_markup=admin_panel())


# --------------------------------------------------------------- confirms


def _confirm(action: str, payload: str):
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Confirm", callback_data=f"cfm:{action}:{payload}")],
            [InlineKeyboardButton(text="✖️ Cancel", callback_data="adm:home")],
        ]
    )


@router.callback_query(F.data.startswith("cfm:"))
async def cb_confirm(callback: CallbackQuery, lang: str) -> None:
    parts = callback.data.split(":")
    action, payload = parts[1], parts[2] if len(parts) > 2 else "go"

    if action == "deluser":
        count = await db.delete_user(int(payload))
        await callback.answer(f"deleted {count}")
        await callback.message.edit_text(f"✅ user <code>{payload}</code> aur {count} sessions delete.")
        return

    if action == "clearsubs":
        count = await db.clear_subs()
        await callback.answer(f"cleared {count}")
        await callback.message.edit_text(f"✅ {count} subs clear.")
        return

    if action == "restore":
        await callback.answer("⏳")
        text = await do_restore(callback.bot, callback.from_user.id)
        await callback.message.edit_text(text)
        return

    if action == "bcancel":
        job = BROADCASTS.get(callback.from_user.id)
        if job:
            job["cancel"] = True
        await callback.answer("cancel requested")
        return

    await callback.answer("—")
