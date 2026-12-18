from __future__ import annotations

from typing import Dict

from telethon import TelegramClient
from telethon.sessions import StringSession


class TelethonGen:
    def __init__(self, api_id: int, api_hash: str) -> None:
        self.client = TelegramClient(
            StringSession(),
            int(api_id),
            api_hash,
            device_model="Venice Session Bot",
            system_version="1.0",
            app_version="1.0",
        )

    async def connect(self) -> None:
        await self.client.connect()

    async def send_code(self, phone: str) -> str:
        await self.connect()
        sent = await self.client.send_code_request(phone)
        return sent.phone_code_hash

    async def sign_in(self, phone: str, code: str, code_hash: str) -> str:
        from telethon.errors import SessionPasswordNeededError

        try:
            await self.client.sign_in(phone=phone, code=code, phone_code_hash=code_hash)
        except SessionPasswordNeededError:
            return "2fa"
        return "ok"

    async def sign_in_password(self, password: str) -> None:
        await self.client.sign_in(password=password)

    async def session_string(self) -> Dict[str, str]:
        return {"telethon": self.client.session.save()}

    async def close(self) -> None:
        try:
            await self.client.disconnect()
        except Exception:
            pass
