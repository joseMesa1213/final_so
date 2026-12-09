"""SQL for hives and their live status (attached node, open alerts, newest readings)."""

from collections.abc import Sequence
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Row, text

from smarthive.db.executor import Executor

COLUMNS = "id, apiary_id, name, hive_type, boxes, installed_on, notes, archived"

# Hive columns plus the node attached right now and the counts of open alerts and open anomalies.
_STATUS = (
    "SELECT h.id, h.apiary_id, h.name, h.hive_type, h.boxes, h.installed_on, h.notes, "
    "h.archived, n.id AS node_id, n.status AS node_status, "
    "COALESCE(n.is_simulated, false) AS simulated, "
    "(SELECT count(*) FROM alerts al WHERE al.hive_id = h.id AND al.state <> 'resolved' "
    "AND al.rule_id <> 'anomaly_detected') AS open_alerts, "
    "(SELECT count(*) FROM alerts al WHERE al.hive_id = h.id AND al.state <> 'resolved' "
    "AND al.rule_id = 'anomaly_detected') AS open_anomalies "
    "FROM hives h JOIN apiaries a ON a.id = h.apiary_id "
    "LEFT JOIN node_assignments na ON na.hive_id = h.id AND na.valid @> now() "
    "LEFT JOIN nodes n ON n.id = na.node_id "
)


async def list_by_apiary(
    db: Executor, apiary_id: UUID, *, include_archived: bool, after: UUID | None, limit: int
) -> Sequence[Row[Any]]:
    return (
        await db.execute(
            text(
                f"SELECT {COLUMNS} FROM hives WHERE apiary_id = :a AND (:arch OR NOT archived) "
                "AND (CAST(:after AS uuid) IS NULL OR id > CAST(:after AS uuid)) ORDER BY id LIMIT :n"
            ),
            {"a": apiary_id, "arch": include_archived, "after": after, "n": limit},
        )
    ).all()


async def insert(db: Executor, apiary_id: UUID, fields: dict[str, Any]) -> Row[Any]:
    """`fields`: name, hive_type, boxes, installed_on and notes."""
    return (
        await db.execute(
            text(
                "INSERT INTO hives (id, apiary_id, name, hive_type, boxes, installed_on, notes) "
                f"VALUES (:id, :a, :name, :hive_type, :boxes, :installed_on, :notes) RETURNING {COLUMNS}"
            ),
            {"id": uuid4(), "a": apiary_id, **fields},
        )
    ).one()


async def get(db: Executor, hive_id: UUID) -> Row[Any]:
    return (await db.execute(text(f"SELECT {COLUMNS} FROM hives WHERE id = :id"), {"id": hive_id})).one()


async def update(db: Executor, hive_id: UUID, changes: dict[str, Any]) -> Row[Any]:
    """`changes` must not be empty. Its keys are column names: they come from the model's own field names,
    never from the request."""
    sets = ", ".join(f"{k} = :{k}" for k in changes)
    return (
        await db.execute(
            text(f"UPDATE hives SET {sets} WHERE id = :id RETURNING {COLUMNS}"), {"id": hive_id, **changes}
        )
    ).one()


async def status_visible(
    db: Executor, *, admin: bool, owner_id: UUID, include_archived: bool, after: UUID | None, limit: int
) -> Sequence[Row[Any]]:
    """Live status of every hive the caller may see; keyset order by id."""
    return (
        await db.execute(
            text(
                _STATUS + "WHERE (:admin OR a.owner_id = :me) AND (:arch OR NOT h.archived) "
                "AND (CAST(:after AS uuid) IS NULL OR h.id > CAST(:after AS uuid)) ORDER BY h.id LIMIT :n"
            ),
            {"admin": admin, "me": owner_id, "arch": include_archived, "after": after, "n": limit},
        )
    ).all()


async def status_of(db: Executor, hive_id: UUID) -> Row[Any]:
    return (await db.execute(text(_STATUS + "WHERE h.id = :id ORDER BY h.id "), {"id": hive_id})).one()


async def latest_readings(db: Executor, hive_ids: list[UUID]) -> Sequence[Row[Any]]:
    """Newest reading of quality ok per hive and quantity, in the last 7 days."""
    return (
        await db.execute(
            text(
                "SELECT DISTINCT ON (hive_id, quantity) hive_id, quantity, value, ts, clock_synced "
                "FROM readings WHERE hive_id = ANY(CAST(:ids AS uuid[])) AND quality = 'ok' "
                "AND ts > now() - interval '7 days' "
                "ORDER BY hive_id, quantity, ts DESC"
            ),
            {"ids": hive_ids},
        )
    ).all()


async def exists(db: Executor, hive_id: UUID) -> bool:
    return (await db.execute(text("SELECT 1 FROM hives WHERE id = :h"), {"h": hive_id})).first() is not None
