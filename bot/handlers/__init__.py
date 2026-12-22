from __future__ import annotations

from aiogram import Router

from . import (
    admin,
    backup,
    errors,
    forcesub,
    generate,
    mysessions,
    owner_tools,
    referral,
    start,
    status,
    support,
    tools,
)


def setup_routers() -> Router:
    root = Router(name="root")
    root.include_router(errors.router)
    root.include_router(forcesub.router)
    root.include_router(start.router)
    root.include_router(status.router)
    root.include_router(referral.router)
    root.include_router(mysessions.router)
    root.include_router(tools.router)
    root.include_router(support.router)
    root.include_router(generate.router)
    root.include_router(admin.router)
    root.include_router(owner_tools.router)
    root.include_router(backup.router)
    return root
