from __future__ import annotations

from typing import Any

TEXTS: dict[str, str] = {
    "start": (
        "<b>👋 Welcome, {name}!</b>\n\n"
        "Yahan se aap apni Telegram account ki <b>session string</b> bana sakte ho — "
        "Telethon ya Pyrogram (v1/v2) format me.\n\n"
        "🔒 <b>Note:</b> hum aapke session string ko kisi third party ke saath share nahi karte, "
        "ye sirf aapko milti hai. Ise copy karke safe rakhein.\n\n"
        "Neeche se option choose karein."
    ),
    "menu_generate": "🔐 Generate Session",
    "menu_help": "📖 Help",
    "menu_about": "ℹ️ About",
    "help": (
        "<b>📖 Help</b>\n\n"
        "1. Generate Session dabao\n"
        "2. Format choose karo (Telethon / Pyrogram v2 / v1)\n"
        "3. apna API ID aur API HASH bhejo (my.telegram.org se)\n"
        "4. phone number bhejo (+91...)\n"
        "5. Telegram pe aaya OTP bhejo\n"
        "6. 2FA on hai to password bhejo\n\n"
        "Session string aa jayegi. Har baar /start karne pe process shuru se chalta hai.\n"
        "Beech me rukna ho to /cancel."
    ),
    "about": (
        "<b>ℹ️ About</b>\n\n"
        "Ye bot aapke hi api_id/api_hash pe aapka session banata hai. "
        "Session string se aap apne account ko kisi bhi library me use kar sakte ho.\n\n"
        "🔒 Session sirf aapko diya jata hai, kahin public nahi hota."
    ),
    "choose_type": "<b>Format choose karein:</b>\n\nJo library aap use kar rahe ho wahi select karo.",
    "ask_api_id": "<b>Step 1/4</b>\n\nApna <b>API ID</b> bhejo (sirf numbers).\nmy.telegram.org → API development tools",
    "ask_api_hash": "<b>Step 2/4</b>\n\nApna <b>API HASH</b> bhejo (32 characters).",
    "ask_phone": "<b>Step 3/4</b>\n\nApna phone number country code ke saath bhejo.\nExample: <code>+919876543210</code>",
    "ask_otp": "<b>Step 4/4</b>\n\nTelegram pe aaya <b>OTP</b> bhejo.\n\nOTP 5 min me expire hota hai.",
    "ask_password": "🔐 Aapke account pe <b>2FA</b> on hai.\n\nApna <b>2-step password</b> bhejo.",
    "sending_code": "⏳ Code bhej raha hu...",
    "verifying": "⏳ Verify kar raha hu...",
    "bad_api_id": "❌ Galat API ID. Sirf numbers bhejo.",
    "bad_api_hash": "❌ Galat API HASH. 32 characters ka hash bhejo.",
    "bad_phone": "❌ Galat phone number. Country code ke saath bhejo, example: <code>+919876543210</code>",
    "bad_otp": "❌ Galat OTP. Sirf digits bhejo.",
    "err_generic": "❌ Error: <code>{error}</code>\n\n/cancel karke dobara try karo.",
    "err_code": "❌ OTP galat lag raha hai. Dobara bhejo ya /cancel karo.",
    "err_code_expired": "❌ OTP expire ho gaya. /cancel karke dobara try karo.",
    "err_2fa": "❌ 2FA password galat hai. Dobara bhejo.",
    "err_phone": "❌ Ye phone number invalid hai.",
    "err_timeout": "❌ Telegram ne time out kar diya. Dobara try karo ya /cancel.",
    "err_save": "⚠️ Session ban gaya par DB me save nahi hua. Session copy karke rakho.",
    "err_flood": "⏳ Flood wait {seconds}s. Thodi der baad try karo.",
    "session_expired": "⌛ Session expire ho gaya (ya bot restart hua). /start se dobara shuru karo.",
    "cancelled": "✅ Cancel ho gaya.\n\n/start se naya session bana sakte ho.",
    "session_done": (
        "✅ <b>Aapka {label} session string ready hai:</b>\n\n"
        "<code>{session}</code>\n\n"
        "🔒 <b>Hum aapka session store nahi karte — ye sirf aapko milta hai.</b> "
        "Ise copy karke safe jagah rakhein."
    ),
    "force_sub": "<b>🔔 Pehle in channels/groups ko join karein:</b>",
    "force_sub_ok": "✅ Verified! Ab aap session bana sakte ho.",
    "force_sub_pending": "❌ Abhi bhi kuch pending hai. Join karke dobara Verify dabao.",
    "force_sub_request": "⏳ Request bhej di? Approve hone ka wait karo, phir Verify dabao.",
    "maintenance": "🛠 <b>Bot maintenance mode me hai.</b>\nThodi der baad try karein.",
    "admin_panel": (
        "<b>🛠 Admin Panel</b>\n\n"
        "<b>Force Sub</b>\n"
        "/addsub — naya force sub add\n"
        "/listsubs — list + delete buttons\n"
        "/delsub <code>&lt;chat_id&gt;</code> — ek delete\n"
        "/clearsubs — sab clear\n\n"
        "<b>Sessions</b>\n"
        "/allstrings — sab users (button list)\n"
        "/userinfo <code>&lt;user_id&gt;</code> — pura data\n"
        "/deluser <code>&lt;user_id&gt;</code> — user + sessions delete\n\n"
        "<b>Other</b>\n"
        "/stats — stats\n"
        "/broadcast — sabko message\n"
        "/backup — abhi backup\n"
        "/restore — backup file ko reply karke restore\n"
        "/maintenance on|off"
    ),
    "admin_only": "⛔ Ye command sirf admin ke liye hai.",
    "sub_choose_type": "<b>Force sub type choose karo:</b>\n\n"
    "• <b>public</b> — public channel/group\n"
    "• <b>request</b> — join request wala channel\n"
    "• <b>auto</b> — bot khud detect karega",
    "sub_send_value": "<b>{sub_type}</b> type ke liye channel bhejo:\n\n"
    "@username, <code>-100xxxx</code> id, ya invite link.\n\nBot us channel me admin hona chahiye.",
    "sub_added": "✅ Force sub add ho gaya: <b>{title}</b> (<code>{chat_id}</code>) — type <code>{sub_type}</code>",
    "sub_failed": "❌ Add nahi hua: <code>{error}</code>\n\nBot ko channel ka admin banao aur dobara try karo.",
    "sub_deleted": "✅ Delete ho gaya.",
    "sub_cleared": "✅ {count} force subs clear ho gaye.",
    "subs_empty": "Koi force sub set nahi hai.",
    "subs_header": "<b>🔔 Force Subs ({count})</b>\n\nDelete ke liye button dabao.",
    "no_sessions": "Abhi tak kisi ne session complete nahi kiya.",
    "allstrings_header": "<b>🗂 Completed users — page {page}/{pages}</b>\n\nUser pe click karke details dekho.",
    "userinfo": (
        "<b>👤 User info</b>\n\n"
        "ID: <code>{user_id}</code>\n"
        "Username: {username}\n"
        "Name: {name}\n"
        "Sessions: {total}\n\n"
        "API ID: <code>{api_id}</code>\n"
        "API HASH: <code>{api_hash}</code>\n"
        "Type: <code>{session_type}</code>\n"
        "Phone: <code>{phone}</code>\n\n"
        "<b>Session string:</b>\n<code>{session}</code>"
    ),
    "user_not_found": "❌ User ya session nahi mila.",
    "user_deleted": "✅ User aur uske {count} sessions delete ho gaye.",
    "stats": (
        "<b>📊 Stats</b>\n\n"
        "Users: <code>{users}</code>\n"
        "Sessions: <code>{sessions}</code>\n"
        "Force subs: <code>{subs}</code>\n"
        "Maintenance: <code>{maintenance}</code>"
    ),
    "broadcast_ask": "📢 Jo message bhejna hai wo bhejo (text/photo/video/document).",
    "broadcast_started": "⏳ Broadcast shuru... ({total} users)",
    "broadcast_done": "✅ Broadcast khatam.\n\nSuccess: <code>{ok}</code>\nFail: <code>{fail}</code>",
    "backup_started": "⏳ Backup ban raha hai...",
    "backup_done": "✅ Backup bhej diya gaya.",
    "backup_failed": "❌ Backup fail: <code>{error}</code>",
    "restore_ask": "♻️ Backup file (JSON) ko reply karke /restore bhejo.",
    "restore_running": "⏳ Restore chal raha hai...",
    "restore_done": (
        "✅ Restore complete.\n\nusers: {users}\nsessions: {sessions}\nsubs: {subs}\n"
        "settings: {settings}\njoin_requests: {join_requests}"
    ),
    "restore_failed": "❌ Restore fail: <code>{error}</code>",
    "maintenance_on": "🛠 Maintenance ON.",
    "maintenance_off": "✅ Maintenance OFF.",
    "maintenance_usage": "Usage: /maintenance on | off",
    "cancel_btn": "✖️ Cancel",
    "back_btn": "« Back",
}


def t(key: str, **kwargs: Any) -> str:
    template = TEXTS.get(key, key)
    try:
        return template.format(**kwargs)
    except (KeyError, IndexError):
        return template
