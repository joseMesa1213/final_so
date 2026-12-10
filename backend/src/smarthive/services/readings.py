"""The time series of one quantity of a hive, raw or aggregated, capped at MAX_POINTS points per answer."""

from datetime import datetime
from uuid import UUID

from smarthive.db.executor import Executor
from smarthive.repositories import readings as repo
from smarthive.schemas.readings import Bucket, Point, Series
from smarthive.services import window

MAX_POINTS = 5000


async def series(
    db: Executor, hive_id: UUID, quantity: str, start: datetime | None, end: datetime | None, bucket: Bucket
) -> Series:
    """Last 24 h by default. Only quality `ok` counts; `truncated` says the range held more points."""
    start, end = window(start, end, days=1)
    rows = await repo.series(db, hive_id, quantity, start, end, bucket, limit=MAX_POINTS + 1)
    return Series(
        hive_id=hive_id,
        quantity=quantity,
        bucket=bucket,
        points=[Point(**r._mapping) for r in rows[:MAX_POINTS]],
        truncated=len(rows) > MAX_POINTS,
    )
