"""SQL for the beekeeper's log and for what the ML jobs write: anomaly windows and predictions."""

import json
from collections.abc import Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Row, text

from smarthive.db.executor import Executor


async def insert_event(
    db: Executor, event_id: UUID, hive_id: UUID, user_id: UUID, fields: dict[str, Any]
) -> None:
    """`fields`: type, started_at, ended_at and data."""
    await db.execute(
        text(
            "INSERT INTO management_events (id, hive_id, type, started_at, ended_at, data, created_by) "
            "VALUES (:id, :h, :t, :s, :e, CAST(:d AS jsonb), :u)"
        ),
        {
            "id": event_id,
            "h": hive_id,
            "t": fields["type"],
            "s": fields["started_at"],
            "e": fields["ended_at"],
            "d": json.dumps(fields["data"]),
            "u": user_id,
        },
    )


async def events(
    db: Executor, hive_id: UUID, start: datetime, end: datetime, limit: int
) -> Sequence[Row[Any]]:
    """Events that overlap [start, end), newest first."""
    return (
        await db.execute(
            text(
                "SELECT id, hive_id, type, started_at, ended_at, data, created_by FROM management_events "
                "WHERE hive_id = :h AND started_at < :e AND coalesce(ended_at, started_at) >= :s "
                "ORDER BY started_at DESC, id LIMIT :n"
            ),
            {"h": hive_id, "s": start, "e": end, "n": limit},
        )
    ).all()


async def anomalies(
    db: Executor, hive_id: UUID, start: datetime, end: datetime, limit: int
) -> Sequence[Row[Any]]:
    """Anomaly windows that overlap [start, end), newest first."""
    return (
        await db.execute(
            text(
                'SELECT id, hive_id, lower(period) AS start, upper(period) AS "end", score, kind, model, '
                "level "
                "FROM anomalies WHERE hive_id = :h AND period && tstzrange(:s, :e) "
                "ORDER BY lower(period) DESC, id LIMIT :n"
            ),
            {"h": hive_id, "s": start, "e": end, "n": limit},
        )
    ).all()


async def latest_predictions(db: Executor, hive_id: UUID, target: str | None) -> Sequence[Row[Any]]:
    """The newest prediction per target, or only for `target` when given."""
    return (
        await db.execute(
            text(
                "SELECT DISTINCT ON (target) hive_id, target, made_at, "
                "extract(epoch FROM horizon) AS horizon_s, "
                "p10, p50, p90, model FROM predictions "
                "WHERE hive_id = :h AND (CAST(:t AS text) IS NULL OR target = :t) "
                "ORDER BY target, made_at DESC"
            ),
            {"h": hive_id, "t": target},
        )
    ).all()
