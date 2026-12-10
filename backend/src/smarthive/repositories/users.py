"""SQL for user accounts."""

from typing import Any
from uuid import UUID

from sqlalchemy import Row, text

from smarthive.db.executor import Executor

PROFILE = "id, email, display_name, role, notify_email, ntfy_topic"


async def profile(db: Executor, user_id: UUID) -> Row[Any] | None:
    return (await db.execute(text(f"SELECT {PROFILE} FROM users WHERE id = :id"), {"id": user_id})).first()


# The columns a user may change about themselves (see smarthive.schemas.me.MePatch).
SETTINGS = ("display_name", "notify_email", "ntfy_topic")


async def update_settings(db: Executor, user_id: UUID, changes: dict[str, Any]) -> None:
    """`changes` holds only keys of SETTINGS, so the column names never come from the request."""
    if unknown := set(changes) - set(SETTINGS):
        raise ValueError(f"not a user setting: {sorted(unknown)}")
    sets = ", ".join(f"{k} = :{k}" for k in changes)
    await db.execute(text(f"UPDATE users SET {sets} WHERE id = :id"), {**changes, "id": user_id})


async def settings(db: Executor, user_id: UUID) -> Row[Any]:
    return (
        await db.execute(text(f"SELECT {', '.join(SETTINGS)} FROM users WHERE id = :id"), {"id": user_id})
    ).one()


async def credentials(db: Executor, email: str) -> Row[Any] | None:
    """id, password_hash and role of the account with this e-mail."""
    return (
        await db.execute(
            text("SELECT id, password_hash, role FROM users WHERE email = :email"), {"email": email}
        )
    ).first()
