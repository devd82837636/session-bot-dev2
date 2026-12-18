# Telegram Session String Generator Bot

Telegram bot jo users ke liye **Telethon / Pyrogram v2 / Pyrogram v1** session string generate karta hai.
Sab kuch free stack pe chalta hai: **GitHub + Render + MongoDB Atlas + UptimeRobot**.

---

## Features

- 3 session formats: `Telethon`, `Pyrogram v2`, `Pyrogram v1` (v1 string v2 se auto-convert hoti hai)
- Poora step-by-step flow: API ID → API HASH → Phone → OTP → 2FA (agar ho) → session
- Har `/start` pe flow **shuru se** — user ke paas DB ka koi access nahi
- Sirf **successful** session hi DB me save hota hai
- Multiple **Force Sub** support, 3 types:
  - `public` — public channel/group membership check
  - `request` — join-request wale channel (bot request approve bhi kar sakta hai)
  - `auto` — bot khud link se type detect karta hai
- Admin-only `/allstrings`: paginated user buttons, click pe `user id + username + api id + api hash + session string`
- Daily **automatic backup 11:00 PM** + manual `/backup`, `/restore` (reply to backup file)
- Startup pe **auto-restore** (agar DB khali ho aur last backup available ho)
- `/maintenance` mode, broadcast, stats, user info
- Users ke commands bot ke command list me, admin ke commands `/admin` ke reply me
- UptimeRobot ke liye HTTP health endpoint

## Commands

### User
| Command | Kaam |
|---|---|
| `/start` | Bot start / menu (har baar fresh flow) |
| `/cancel` | Chal raha process cancel |

### Admin (sirf `/admin` ke reply me dikhte hain)
| Command | Kaam |
|---|---|
| `/admin` | Admin panel + command list |
| `/addsub` | Force sub add (type choose karke) |
| `/listsubs` | Sab force subs + delete buttons |
| `/delsub <chat_id>` | Ek force sub delete |
| `/clearsubs` | Sab force subs clear |
| `/allstrings` | Sab completed users, button list |
| `/userinfo <user_id>` | Ek user ka pura data |
| `/deluser <user_id>` | User + uske sessions delete |
| `/stats` | Users / sessions count |
| `/broadcast` | Sab users ko message |
| `/backup` | Turant backup file |
| `/restore` | Backup file ko reply karke restore |
| `/maintenance on\|off` | Bot lock/unlock (users ke liye) |

## Environment Variables

| Key | Zaroori | Detail |
|---|---|---|
| `BOT_TOKEN` | Haan | @BotFather se |
| `ADMIN_IDS` | Haan | Comma separated ids, pehla id primary admin |
| `MONGO_URI` | Haan | MongoDB Atlas connection string |
| `DB_NAME` | Nahi | Default `session_bot` |
| `BACKUP_CHANNEL` | Nahi | Extra backup copy ke liye channel id |
| `AUTO_RESTORE` | Nahi | Default `true` |
| `TZ` | Nahi | Default `Asia/Kolkata` |
| `BACKUP_HOUR` / `BACKUP_MINUTE` | Nahi | Default `23` / `0` |
| `PORT` | Render auto | Keepalive server |
| `SESSION_TTL_MINUTES` | Nahi | Default `25` |

## Deploy (Render)

1. Repo GitHub pe push karo (private rakhna better hai).
2. MongoDB Atlas pe free M0 cluster → DB user → Network Access me `0.0.0.0/0` allow → connection string copy.
3. Render → **New → Web Service** → repo connect.
4. Runtime: `Python 3.11.9` (ya `runtime.txt` use karo).
5. Build Command: `pip install -r requirements.txt`
6. Start Command: `python -m bot`
7. Env vars add karo (upar wali list) → Deploy.
8. Deploy hone ke baad URL ko UptimeRobot me `/health` path ke saath 5-min monitor lagao.
9. Bot ko force-sub channels me **admin** banao (warna verify fail hoga).
10. Backup ke liye `BACKUP_CHANNEL` ek private channel rakho aur bot ko admin banao.

## Common Errors & Fix

| Error | Fix |
|---|---|
| `Missing env vars` | Render env me BOT_TOKEN / ADMIN_IDS / MONGO_URI add karo |
| `ServerSelectionTimeoutError` | Atlas Network Access me `0.0.0.0/0` add karo, URI me password URL-encode karo |
| `ChatAdminRequired` on force sub | Bot ko us channel ka admin banao |
| `ApiIdInvalid` user side pe | User galat api_id de raha hai, `/cancel` karke dobara |
| `FloodWait` | Thodi der baad try karo, same number pe bar-bar code mat maango |
| Session expire ho gaya | Flow dobara `/start` se — TTL 25 min |
| Restart ke baad data gayab | `/restore` se last backup file reply karo (auto-restore bhi on hai) |
| `pyrogram` install fail | `runtime.txt` me `python-3.11.9` rakho |
| Bot reply nahi kar raha | UptimeRobot + logs check, Render service sleep ho gayi hogi |

## Note

Bot users ko batata hai ki session unke paas hi rehta hai; admin panel se aap sab dekhte ho. Disclaimer text `bot/texts.py` me `session_done` ke andar hai — apne hisaab se badal sakte ho.
