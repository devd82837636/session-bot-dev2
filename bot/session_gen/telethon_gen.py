from __future__ import annotations

import asyncio
from typing import Dict

from telethon import TelegramClient
from telethon.sessions import StringSession

TIMEOUT = 60


class TelethonGen:
    def __init__(self, api_id: int, api_hash: str) -> None:
        self.client = TelegramClient(
            StringSession(),
            int(api_id),
            api_hash,
            device_model="Venice Session Bot",
            system_version="1.0",
            app_version="1.0",
            connection_retries=3,
            timeout=20,
        )

    async def connect(self) -> None:
        if not self.client.is_connected():
            await asyncio.wait_for(self.client.connect(), TIMEOUT)

    async def send_code(self, phone: str) -> str:
        await self.connect()
        sent = await asyncio.wait_for(self.client.send_code_request(phone), TIMEOUT)
        return sent.phone_code_hash

    async def resend_code(self, phone: str) -> str:
        await self.connect()
        sent = await asyncio.wait_for(self.client.send_code_request(phone), TIMEOUT)
        return sent.phone_code_hash

    async def sign_in(self, phone: str, code: str, code_hash: str) -> str:
        from telethon.errors import SessionPasswordNeededError

        try:
            await asyncio.wait_for(
                self.client.sign_in(phone=phone, code=code, phone_code_hash=code_hash), TIMEOUT
            )
        except SessionPasswordNeededError:
            return "2fa"
        return "ok"

    async def sign_in_password(self, password: str) -> None:
        await asyncio.wait_for(self.client.sign_in(password=password), TIMEOUT)

    async def session_string(self) -> Dict[str, str]:
        value = self.client.session.save()
        if not value:
            raise RuntimeError("Session save fail ho gaya, dobara try karo.")
        return {"telethon": value}

    async def close(self) -> None:
        try:
            await self.client.disconnect()
        except Exception:
            pass
