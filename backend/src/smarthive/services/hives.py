"""Hives of an apiary, and the live status the dashboard shows for each one."""

from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import Row

from smarthive.db.executor import Executor
from smarthive.repositories import hives as repo
from smarthive.schemas.hives import Hive, HiveIn, HiveStatus, Latest
from smarthive.services import Caller, Page, is_admin, paginate


async def list_in_apiary(
    db: Executor, apiary_id: UUID, *, include_archived: bool, after: UUID | None, limit: int
) -> Page[Hive]:
    rows = await repo.list_by_apiary(
        db, apiary_id, include_archived=include_archived, after=after, limit=limit + 1
    )
    return paginate([Hive(**r._mapping) for r in rows], limit, lambda h: h.id)


async def create(db: Executor, apiary_id: UUID, data: HiveIn) -> Hive:
    return Hive(**(await repo.insert(db, apiary_id, data.model_dump()))._mapping)


async def get(db: Executor, hive_id: UUID) -> Hive:
    return Hive(**(await repo.get(db, hive_id))._mapping)


async def update(db: Executor, hive_id: UUID, changes: dict[str, Any]) -> Hive:
    """Apply only the fields present; with nothing to change, return the hive as it is."""
    if not changes:
        return await get(db, hive_id)
    return Hive(**(await repo.update(db, hive_id, changes))._mapping)


async def list_status(
    db: Executor, caller: Caller, *, include_archived: bool, after: UUID | None, limit: int
) -> Page[HiveStatus]:
    rows = await repo.status_visible(
        db,
        admin=is_admin(caller),
        owner_id=caller.id,
        include_archived=include_archived,
        after=after,
        limit=limit + 1,
    )
    return paginate(await _with_latest(db, rows), limit, lambda h: h.id)


async def status_of(db: Executor, hive_id: UUID) -> HiveStatus:
    return (await _with_latest(db, [await repo.status_of(db, hive_id)]))[0]


async def _with_latest(db: Executor, rows: Sequence[Row[Any]]) -> list[HiveStatus]:
    """Attach to each hive its newest good reading per quantity (one query for all of them)."""
    latest: dict[UUID, dict[str, Latest]] = {r.id: {} for r in rows}
    for r in await repo.latest_readings(db, list(latest)):
        latest[r.hive_id][r.quantity] = Latest(value=r.value, ts=r.ts, clock_synced=r.clock_synced)
    return [HiveStatus(**r._mapping, latest=latest[r.id]) for r in rows]
