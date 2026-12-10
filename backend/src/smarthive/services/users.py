"""The signed-in user, as the rest of the system sees them."""

from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from smarthive.db.executor import Executor
from smarthive.repositories import users as repo


@dataclass(frozen=True)
class User:
    id: UUID
    email: str
    display_name: str
    role: Literal["beekeeper", "admin"]
    notify_email: bool
    ntfy_topic: str | None


async def get(db: Executor, user_id: UUID) -> User | None:
    """None when the account no longer exists (it was deleted after its token was issued)."""
    row = await repo.profile(db, user_id)
    if row is None:
        return None
    return User(row.id, row.email, row.display_name, row.role, row.notify_email, row.ntfy_topic)
