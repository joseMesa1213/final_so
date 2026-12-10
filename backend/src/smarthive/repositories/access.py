"""SQL that answers "may this user see that?" for an apiary or a hive.

An admin sees everything; a beekeeper sees what they own.
"""

from uuid import UUID

from sqlalchemy import text

from smarthive.db.executor import Executor


async def apiary_visible(db: Executor, apiary_id: UUID, *, admin: bool, owner_id: UUID) -> bool:
    row = (
        await db.execute(
            text("SELECT id FROM apiaries WHERE id = :id AND (:admin OR owner_id = :me)"),
            {"id": apiary_id, "admin": admin, "me": owner_id},
        )
    ).first()
    return row is not None


async def hive_visible(db: Executor, hive_id: UUID, *, admin: bool, owner_id: UUID) -> bool:
    row = (
        await db.execute(
            text(
                "SELECT h.id FROM hives h JOIN apiaries a ON a.id = h.apiary_id "
                "WHERE h.id = :id AND (:admin OR a.owner_id = :me)"
            ),
            {"id": hive_id, "admin": admin, "me": owner_id},
        )
    ).first()
    return row is not None


async def visible_hives(db: Executor, hive_ids: list[UUID], *, admin: bool, owner_id: UUID) -> list[UUID]:
    """The ids among `hive_ids` of hives that exist and that the user may see."""
    rows = (
        await db.execute(
            text(
                "SELECT h.id FROM hives h JOIN apiaries a ON a.id = h.apiary_id "
                "WHERE h.id = ANY(CAST(:ids AS uuid[])) AND (:admin OR a.owner_id = :me)"
            ),
            {"ids": [str(i) for i in hive_ids], "admin": admin, "me": owner_id},
        )
    ).all()
    return [r.id for r in rows]
