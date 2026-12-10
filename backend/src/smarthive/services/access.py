"""Who may see an apiary or a hive. Something the caller may not see is reported as not found, not as
forbidden, so the ids of other people's apiaries and hives stay hidden."""

from uuid import UUID

from smarthive.db.executor import Executor
from smarthive.repositories import access as repo
from smarthive.services import Caller, is_admin
from smarthive.services.errors import NotFound


async def apiary(db: Executor, caller: Caller, apiary_id: UUID) -> UUID:
    if not await repo.apiary_visible(db, apiary_id, admin=is_admin(caller), owner_id=caller.id):
        raise NotFound("Apiary not found")
    return apiary_id


async def hive(db: Executor, caller: Caller, hive_id: UUID) -> UUID:
    if not await repo.hive_visible(db, hive_id, admin=is_admin(caller), owner_id=caller.id):
        raise NotFound("Hive not found")
    return hive_id


async def hives(db: Executor, caller: Caller, hive_ids: list[UUID]) -> list[UUID]:
    """The hives among `hive_ids` the caller may see. The others are dropped without saying why."""
    return await repo.visible_hives(db, hive_ids, admin=is_admin(caller), owner_id=caller.id)
