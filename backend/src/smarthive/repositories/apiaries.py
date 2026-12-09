"""SQL for apiaries."""

from collections.abc import Sequence
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Row, text

from smarthive.db.executor import Executor

COLUMNS = "id, owner_id, name, lat, lon, timezone"


async def list_visible(
    db: Executor, *, admin: bool, owner_id: UUID, after: UUID | None, limit: int
) -> Sequence[Row[Any]]:
    """All apiaries for an administrator, otherwise those `owner_id` owns; keyset order by id."""
    return (
        await db.execute(
            text(
                f"SELECT {COLUMNS} FROM apiaries "
                "WHERE (:admin OR owner_id = :me) "
                "AND (CAST(:after AS uuid) IS NULL OR id > CAST(:after AS uuid)) "
                "ORDER BY id LIMIT :n"
            ),
            {"admin": admin, "me": owner_id, "after": after, "n": limit},
        )
    ).all()


async def insert(
    db: Executor, *, owner_id: UUID, name: str, lat: float | None, lon: float | None, timezone: str
) -> Row[Any]:
    return (
        await db.execute(
            text(
                "INSERT INTO apiaries (id, owner_id, name, lat, lon, timezone) "
                f"VALUES (:id, :me, :name, :lat, :lon, :tz) RETURNING {COLUMNS}"
            ),
            {"id": uuid4(), "me": owner_id, "name": name, "lat": lat, "lon": lon, "tz": timezone},
        )
    ).one()


async def get(db: Executor, apiary_id: UUID) -> Row[Any]:
    return (await db.execute(text(f"SELECT {COLUMNS} FROM apiaries WHERE id = :id"), {"id": apiary_id})).one()
