from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

# A closed set, so the repository can put the interval into time_bucket() as a literal without injection risk.
Bucket = Literal["raw", "1m", "5m", "15m", "1h", "1d"]


class Point(BaseModel):
    ts: datetime
    value: float | None
    min: float | None = None
    max: float | None = None
    n: int = 1


class Series(BaseModel):
    hive_id: UUID
    quantity: str
    bucket: Bucket
    points: list[Point]
    truncated: bool
