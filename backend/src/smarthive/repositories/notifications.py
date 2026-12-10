"""SQL for the in-app inbox: the notifications of channel 'app', joined with their alert."""

from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import Row, text

from smarthive.db.executor import Executor


async def inbox(
    db: Executor, user_id: UUID, *, unread: bool, after: int | None, limit: int
) -> Sequence[Row[Any]]:
    """Newest first, keyset on the id: only ids below `after` when given."""
    return (
        await db.execute(
            text(
                "SELECT n.id, n.alert_id, a.hive_id, a.severity, a.title, a.state AS alert_state, "
                "a.opened_at AS created_at, n.read_at "
                "FROM notifications n JOIN alerts a ON a.id = n.alert_id "
                "WHERE n.user_id = :me AND n.channel = 'app' AND (NOT :unread OR n.read_at IS NULL) "
                "AND (CAST(:after AS bigint) IS NULL OR n.id < :after) "
                "ORDER BY n.id DESC LIMIT :n"
            ),
            {"me": user_id, "unread": unread, "after": after, "n": limit},
        )
    ).all()


async def count_unread(db: Executor, user_id: UUID) -> int:
    count: int = (
        await db.execute(
            text(
                "SELECT count(*) FROM notifications "
                "WHERE user_id = :me AND channel = 'app' AND read_at IS NULL"
            ),
            {"me": user_id},
        )
    ).scalar_one()
    return count


async def mark_all_read(db: Executor, user_id: UUID) -> None:
    await db.execute(
        text(
            "UPDATE notifications SET read_at = now() "
            "WHERE user_id = :me AND channel = 'app' AND read_at IS NULL"
        ),
        {"me": user_id},
    )


async def mark_read(db: Executor, notification_id: int, user_id: UUID) -> bool:
    """False when it does not exist or is someone else's. Reading it twice keeps the first time."""
    done = await db.execute(
        text(
            "UPDATE notifications SET read_at = coalesce(read_at, now()) "
            "WHERE id = :id AND user_id = :me AND channel = 'app'"
        ),
        {"id": notification_id, "me": user_id},
    )
    return done.rowcount > 0
