from __future__ import annotations

from typing import Any, Dict, List

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from .i18n import available, native_name


def _btn(text: str, data: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=data)


def main_menu(lang: str) -> InlineKeyboardMarkup:
    from .i18n import t

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_btn(t("btn_generate", lang), "gen:start")],
            [_btn(t("btn_mysessions", lang), "my:0"), _btn(t("btn_lang", lang), "lang:0")],
            [_btn(t("btn_help", lang), "menu:help"), _btn(t("btn_about", lang), "menu:about")],
        ]
    )


def info_menu(lang: str) -> InlineKeyboardMarkup:
    from .i18n import t

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_btn(t("btn_terms", lang), "menu:terms"), _btn(t("btn_privacy", lang), "menu:privacy")],
            [_btn(t("btn_back", lang), "menu:home")],
        ]
    )


def back_menu(lang: str) -> InlineKeyboardMarkup:
    from .i18n import t

    return InlineKeyboardMarkup(inline_keyboard=[[_btn(t("btn_back", lang), "menu:home")]])


def cancel_kb(lang: str) -> InlineKeyboardMarkup:
    from .i18n import t

    return InlineKeyboardMarkup(inline_keyboard=[[_btn(t("btn_cancel", lang), "gen:cancel")]])


def otp_kb(lang: str) -> InlineKeyboardMarkup:
    from .i18n import t

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_btn(t("btn_resend", lang), "gen:resend")],
            [_btn(t("btn_cancel", lang), "gen:cancel")],
        ]
    )


def session_types(lang: str) -> InlineKeyboardMarkup:
    from .i18n import t

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_btn("Telethon", "gen:type:telethon")],
            [_btn("Pyrogram v2", "gen:type:pyrogram2")],
            [_btn("Pyrogram v1", "gen:type:pyrogram1")],
            [_btn(t("btn_cancel", lang), "gen:cancel")],
        ]
    )


def after_session(lang: str, session_id: str) -> InlineKeyboardMarkup:
    from .i18n import t

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_btn(t("btn_download", lang), f"dl:{session_id}")],
            [_btn(t("btn_generate", lang), "gen:start"), _btn(t("btn_mysessions", lang), "my:0")],
        ]
    )


def force_sub(subs: List[Dict[str, Any]], lang: str) -> InlineKeyboardMarkup:
    from .i18n import t

    rows: List[List[InlineKeyboardButton]] = []
    for sub in subs:
        label = sub.get("title") or str(sub.get("chat_id"))
        rows.append([InlineKeyboardButton(text=f"➡️ {label}"[:60], url=sub.get("link") or "https://t.me/")])
    rows.append([_btn(t("force_sub_ok", lang), "vsub:check")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def langs(current: str, page: int = 0, per_page: int = 5) -> InlineKeyboardMarkup:
    from .i18n import t

    items = available()
    start = page * per_page
    slice_ = items[start:start + per_page]
    rows: List[List[InlineKeyboardButton]] = []
    for code in slice_:
        mark = "✅ " if code == current else ""
        rows.append([_btn(f"{mark}{native_name(code)}", f"lang:set:{code}")])

    nav: List[InlineKeyboardButton] = []
    if page > 0:
        nav.append(_btn("«", f"lang:{page - 1}"))
    nav.append(_btn(f"{page + 1}/{(len(items) + per_page - 1) // per_page}", "lang:noop"))
    if start + per_page < len(items):
        nav.append(_btn("»", f"lang:{page + 1}"))
    rows.append(nav)
    rows.append([_btn(t("btn_back", current), "menu:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def confirm(action: str, payload: str, lang: str) -> InlineKeyboardMarkup:
    from .i18n import t

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_btn(t("btn_confirm", lang), f"cfm:{action}:{payload}")],
            [_btn(t("btn_cancel", lang), "menu:home")],
        ]
    )


def confirm_kb(action: str, payload: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_btn("✅ Confirm", f"cfm:{action}:{payload}")],
            [_btn("✖️ Cancel", "adm:home")],
        ]
    )


def my_sessions(items: List[Dict[str, Any]], lang: str) -> InlineKeyboardMarkup:
    from .i18n import t

    rows: List[List[InlineKeyboardButton]] = []
    for item in items:
        label = f"{item['label']} · {item['type']}"
        rows.append([_btn(label[:58], f"myv:{item['id']}")])
    rows.append([_btn(t("btn_back", lang), "menu:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def my_session_detail(session_id: str, lang: str) -> InlineKeyboardMarkup:
    from .i18n import t

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_btn(t("btn_download", lang), f"dl:{session_id}")],
            [_btn(t("btn_revoke", lang), f"myr:{session_id}")],
            [_btn(t("btn_back", lang), "my:0")],
        ]
    )


def tool_types(prefix: str, lang: str) -> InlineKeyboardMarkup:
    from .i18n import t

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_btn("Telethon", f"{prefix}:telethon")],
            [_btn("Pyrogram v2", f"{prefix}:pyrogram2")],
            [_btn("Pyrogram v1", f"{prefix}:pyrogram1")],
            [_btn(t("btn_cancel", lang), "gen:cancel")],
        ]
    )


def admin_panel() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_btn("🔔 Subs", "adm:subs"), _btn("🗂 All Strings", "as:0")],
            [_btn("📊 Stats", "adm:stats"), _btn("💾 Backup", "adm:backup")],
            [_btn("🛠 Maintenance", "adm:maint")],
        ]
    )


def sub_types() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_btn("public", "sub:type:public")],
            [_btn("request", "sub:type:request")],
            [_btn("auto", "sub:type:auto")],
            [_btn("✖️ Cancel", "adm:subs")],
        ]
    )


def subs_list(subs: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=f"🗑 {(sub.get('title') or sub.get('chat_id'))}"[:60],
                callback_data=f"sub:del:{sub['chat_id']}",
            )
        ]
        for sub in subs
    ]
    rows.append([_btn("🧹 Clear All", "sub:clear")])
    rows.append([_btn("« Back", "adm:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def strings_page(entries: List[Dict[str, Any]], page: int, total_pages: int) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []

    rows.append(
        [
            _btn("all", "as:type:all"),
            _btn("telethon", "as:type:telethon"),
            _btn("v2", "as:type:pyrogram2"),
            _btn("v1", "as:type:pyrogram1"),
        ]
    )

    for entry in entries:
        name = entry.get("label") or str(entry.get("user_id"))
        rows.append([_btn(name[:58], f"as:{page}:{entry['user_id']}")])

    nav: List[InlineKeyboardButton] = []
    if page > 0:
        nav.append(_btn("« Prev", f"as:{page - 1}"))
    nav.append(_btn(f"{page + 1}/{total_pages}", "as:noop"))
    if page + 1 < total_pages:
        nav.append(_btn("Next »", f"as:{page + 1}"))
    rows.append(nav)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def user_detail(user_id: int, page: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_btn("🗑 Delete User", f"usr:del:{user_id}")],
            [_btn("« Back", f"as:{page}")],
        ]
    )
