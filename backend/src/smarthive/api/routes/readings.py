from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query

from smarthive.api.deps import Conn, HiveId
from smarthive.schemas.readings import Bucket, Series
from smarthive.services import readings as service

router = APIRouter(tags=["readings"])


@router.get("/api/v1/hives/{hive_id}/readings", response_model=Series, summary="One quantity over time")
async def hive_readings(
    hive_id: HiveId,
    conn: Conn,
    quantity: Annotated[str, Query(min_length=1, max_length=64)],
    start: datetime | None = None,
    end: datetime | None = None,
    bucket: Bucket = "raw",
) -> Series:
    """Oldest first, last 24 h by default. Only quality `ok` counts; `truncated` flags a capped range."""
    return await service.series(conn, hive_id, quantity, start, end, bucket)
