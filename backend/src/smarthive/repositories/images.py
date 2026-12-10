"""SQL for the stored images: metadata, the gallery of a hive, and who owns each one."""

from collections.abc import Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Row, text

from smarthive.db.executor import Executor

COLUMNS = "id, node_id, hive_id, captured_at, clock_synced, reason, sha256, bytes, width, height, objects"


async def sha256_of(db: Executor, image_id: UUID) -> str | None:
    row = (await db.execute(text("SELECT sha256 FROM images WHERE id = :i"), {"i": image_id})).first()
    return None if row is None else str(row.sha256)


async def insert(db: Executor, fields: dict[str, Any]) -> None:
    """`fields`: id, node_id, captured_at, clock_synced, reason, path, sha256, bytes, width, height,
    objects (a JSON array) and expires_at. The hive is the one the node was assigned to when it took it."""
    await db.execute(
        text(
            "INSERT INTO images (id, node_id, hive_id, captured_at, clock_synced, reason, path, sha256, "
            "bytes, width, height, objects, expires_at) VALUES (:id, :node_id, "
            "(SELECT hive_id FROM node_assignments WHERE node_id = :node_id "
            "AND valid @> CAST(:captured_at AS timestamptz) LIMIT 1), "
            "CAST(:captured_at AS timestamptz), :clock_synced, :reason, :path, :sha256, :bytes, :width, "
            ":height, CAST(:objects AS jsonb), :expires_at)"
        ),
        fields,
    )


async def gallery(
    db: Executor,
    hive_id: UUID,
    *,
    reason: str | None,
    start: datetime | None,
    end: datetime | None,
    after: tuple[datetime, UUID] | None,
    limit: int,
) -> Sequence[Row[Any]]:
    """Newest first, keyset on (captured_at, id): only images before `after` when given."""
    after_ts, after_id = after if after is not None else (None, None)
    return (
        await db.execute(
            text(
                f"SELECT {COLUMNS} FROM images WHERE hive_id = :h "
                "AND (CAST(:reason AS text) IS NULL OR reason = :reason) "
                "AND (CAST(:start AS timestamptz) IS NULL OR captured_at >= :start) "
                "AND (CAST(:end AS timestamptz) IS NULL OR captured_at < :end) "
                "AND (CAST(:ats AS timestamptz) IS NULL "
                "OR (captured_at, id) < (CAST(:ats AS timestamptz), CAST(:aid AS uuid))) "
                "ORDER BY captured_at DESC, id DESC LIMIT :n"
            ),
            {
                "h": hive_id,
                "reason": reason,
                "start": start,
                "end": end,
                "ats": after_ts,
                "aid": after_id,
                "n": limit,
            },
        )
    ).all()


async def with_owner(db: Executor, image_id: UUID) -> Row[Any] | None:
    """The image row with its stored path, plus the owner of its hive (None when it has no hive)."""
    return (
        await db.execute(
            text(
                "SELECT i.*, a.owner_id FROM images i LEFT JOIN hives h ON h.id = i.hive_id "
                "LEFT JOIN apiaries a ON a.id = h.apiary_id WHERE i.id = :i"
            ),
            {"i": image_id},
        )
    ).first()
