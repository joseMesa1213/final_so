"""SQL for the time series of one quantity: raw readings, or aggregated with TimescaleDB's time_bucket()."""

from collections.abc import Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Row, text

from smarthive.db.executor import Executor
from smarthive.schemas.readings import Bucket

_INTERVAL = {"1m": "1 minute", "5m": "5 minutes", "15m": "15 minutes", "1h": "1 hour", "1d": "1 day"}
_WHERE = "WHERE hive_id = :h AND quantity = :q AND quality = 'ok' AND ts >= :s AND ts < :e"


async def series(
    db: Executor, hive_id: UUID, quantity: str, start: datetime, end: datetime, bucket: Bucket, limit: int
) -> Sequence[Row[Any]]:
    """Oldest first. Raw rows carry ts and value; bucketed ones also min, max and n."""
    if bucket == "raw":
        sql = f"SELECT ts, value FROM readings {_WHERE} ORDER BY ts LIMIT :n"
    else:
        # the interval comes from the closed Bucket set, never from the request text
        sql = (
            f"SELECT time_bucket('{_INTERVAL[bucket]}', ts) AS ts, avg(value) AS value, "
            f"min(value) AS min, max(value) AS max, count(*) AS n FROM readings {_WHERE} "
            "GROUP BY 1 ORDER BY 1 LIMIT :n"
        )
    params = {"h": hive_id, "q": quantity, "s": start, "e": end, "n": limit}
    return (await db.execute(text(sql), params)).all()
