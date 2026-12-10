"""The signed-in user's own profile and notification settings, and their in-app inbox."""

from typing import Any
from uuid import UUID

from smarthive.db.executor import Executor
from smarthive.repositories import notifications
from smarthive.repositories import users as users_repo
from smarthive.schemas.me import Me, Notification
from smarthive.services import Page, paginate
from smarthive.services.errors import Invalid, NotFound
from smarthive.services.users import User

_NOT_NULL = ("display_name", "notify_email")


def profile(user: User) -> Me:
    return Me(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        notify_email=user.notify_email,
        ntfy_topic=user.ntfy_topic,
    )


async def update(db: Executor, user: User, changes: dict[str, Any]) -> Me:
    """Apply only the fields present. An empty ntfy topic turns ntfy off; the other two cannot be null."""
    changes = dict(changes)
    if changes.get("ntfy_topic") == "":
        changes["ntfy_topic"] = None
    for field in _NOT_NULL:
        if field in changes and changes[field] is None:
            raise Invalid(f"{field} cannot be null")
    if changes:
        await users_repo.update_settings(db, user.id, changes)
    row = await users_repo.settings(db, user.id)
    return profile(user).model_copy(update=dict(row._mapping))


async def inbox(
    db: Executor, user_id: UUID, *, unread: bool, after: int | None, limit: int
) -> tuple[Page[Notification], int]:
    """One page of notifications, newest first, and how many of all of them are unread."""
    rows = await notifications.inbox(db, user_id, unread=unread, after=after, limit=limit + 1)
    count = await notifications.count_unread(db, user_id)
    return paginate([Notification(**r._mapping) for r in rows], limit), count


async def read_all(db: Executor, user_id: UUID) -> None:
    await notifications.mark_all_read(db, user_id)


async def read_one(db: Executor, user_id: UUID, notification_id: int) -> None:
    if not await notifications.mark_read(db, notification_id, user_id):
        raise NotFound("Notification not found")
