"""Apiaries: a beekeeper sees the apiaries they own; an administrator sees all of them."""

from uuid import UUID

from smarthive.db.executor import Executor
from smarthive.repositories import apiaries as repo
from smarthive.schemas.apiaries import Apiary, ApiaryIn
from smarthive.services import Caller, Page, is_admin, paginate


async def list_visible(db: Executor, caller: Caller, *, after: UUID | None, limit: int) -> Page[Apiary]:
    rows = await repo.list_visible(
        db, admin=is_admin(caller), owner_id=caller.id, after=after, limit=limit + 1
    )
    return paginate([Apiary(**r._mapping) for r in rows], limit, lambda a: a.id)


async def create(db: Executor, owner: Caller, data: ApiaryIn) -> Apiary:
    row = await repo.insert(
        db, owner_id=owner.id, name=data.name, lat=data.lat, lon=data.lon, timezone=data.timezone
    )
    return Apiary(**row._mapping)


async def get(db: Executor, apiary_id: UUID) -> Apiary:
    return Apiary(**(await repo.get(db, apiary_id))._mapping)
