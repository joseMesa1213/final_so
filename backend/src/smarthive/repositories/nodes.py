"""SQL for the node registry and for attaching nodes to hives over time (node_assignments)."""

from collections.abc import Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Row, text
from sqlalchemy.exc import IntegrityError

from smarthive.db.executor import Executor

_COLUMNS = (
    "id, is_simulated AS simulated, status, last_seen_at, registered_at, "
    "COALESCE(device_token_hash, '') <> '' AS has_token"
)
_NODE = (
    f"SELECT {_COLUMNS}, "
    "(SELECT hive_id FROM node_assignments a WHERE a.node_id = n.id AND a.valid @> now() LIMIT 1) AS hive_id "
    "FROM nodes n"
)
# Tables whose rows carry the hive they were measured in, with the column that says when.
_ATTRIBUTED = (
    ("readings", "ts"),
    ("detection_events", "first_seen"),
    ("images", "captured_at"),
    ("vision_summaries", "window_start"),
)


async def get(db: Executor, node_id: str) -> Row[Any] | None:
    return (await db.execute(text(f"{_NODE} WHERE n.id = :id"), {"id": node_id})).first()


async def list_all(db: Executor) -> Sequence[Row[Any]]:
    return (await db.execute(text(f"{_NODE} ORDER BY n.id"))).all()


async def insert_if_absent(db: Executor, node_id: str, *, simulated: bool) -> None:
    await db.execute(
        text("INSERT INTO nodes (id, is_simulated) VALUES (:id, :sim) ON CONFLICT (id) DO NOTHING"),
        {"id": node_id, "sim": simulated},
    )


async def set_token_hash(db: Executor, node_id: str, token_hash: str) -> None:
    await db.execute(
        text("UPDATE nodes SET device_token_hash = :h WHERE id = :id"), {"id": node_id, "h": token_hash}
    )


async def open_assignment(db: Executor, node_id: str, hive_id: UUID, valid_from: datetime | None) -> bool:
    """Attach from `valid_from` (default now) with no end. False when it overlaps another assignment of the
    node: the exclusion constraint on node_assignments refuses it."""
    try:
        await db.execute(
            text(
                "INSERT INTO node_assignments (node_id, hive_id, valid) "
                "VALUES (:n, :h, tstzrange(COALESCE(CAST(:from AS timestamptz), now()), NULL))"
            ),
            {"n": node_id, "h": hive_id, "from": valid_from},
        )
    except IntegrityError:
        return False
    return True


async def attribute_orphan_rows(db: Executor, node_id: str, hive_id: UUID, since: datetime | None) -> None:
    """Rows the node stored while it had no hive, from `since` (default now) on, now belong to `hive_id`."""
    for table, column in _ATTRIBUTED:
        await db.execute(
            text(
                f"UPDATE {table} SET hive_id = :h WHERE node_id = :n AND hive_id IS NULL "
                f"AND {column} >= COALESCE(CAST(:from AS timestamptz), now())"
            ),
            {"n": node_id, "h": hive_id, "from": since},
        )


async def close_assignment(db: Executor, node_id: str) -> bool:
    """End the node's current open assignment now. False when it had none."""
    done = await db.execute(
        text(
            "UPDATE node_assignments SET valid = tstzrange(lower(valid), now()) "
            "WHERE node_id = :n AND valid @> now() AND upper_inf(valid)"
        ),
        {"n": node_id},
    )
    return done.rowcount != 0


async def id_by_token_hash(db: Executor, token_hash: str) -> str | None:
    """The node whose current device token has this hash."""
    row = (
        await db.execute(text("SELECT id FROM nodes WHERE device_token_hash = :h"), {"h": token_hash})
    ).first()
    return None if row is None else str(row.id)
