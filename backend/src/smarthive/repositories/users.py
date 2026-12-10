"""SQL for user accounts."""

from typing import Any
from uuid import UUID

from sqlalchemy import Row, text

from smarthive.db.executor import Executor

PROFILE = "id, email, display_name, role, notify_email, ntfy_topic"


async def profile(db: Executor, user_id: UUID) -> Row[Any] | None:
    return (await db.execute(text(f"SELECT {PROFILE} FROM users WHERE id = :id"), {"id": user_id})).first()
