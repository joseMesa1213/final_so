from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field


class Hive(BaseModel):
    id: UUID
    apiary_id: UUID
    name: str
    hive_type: str | None
    boxes: int | None
    installed_on: date | None
    notes: str | None
    archived: bool


class HivePage(BaseModel):
    items: list[Hive]
    next_cursor: str | None


class Latest(BaseModel):
    value: float | None
    ts: datetime
    clock_synced: bool


class HiveStatus(Hive):
    node_id: str | None
    node_status: str | None
    simulated: bool  # the attached node is a simulator; its data must never pass for a real colony
    open_alerts: int  # anomalies are not alerts to act on, so they are counted apart (US17)
    open_anomalies: int
    latest: dict[str, Latest]  # newest good reading per quantity, last 7 days


class HiveStatusPage(BaseModel):
    items: list[HiveStatus]
    next_cursor: str | None


class HiveIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    hive_type: str | None = Field(None, max_length=64)
    boxes: int | None = Field(None, ge=1, le=20)
    installed_on: date | None = None
    notes: str | None = Field(None, max_length=4000)


class HivePatch(BaseModel):
    """Only the fields present in the body change; null clears a nullable one."""

    name: str | None = Field(None, min_length=1, max_length=200)
    hive_type: str | None = Field(None, max_length=64)
    boxes: int | None = Field(None, ge=1, le=20)
    installed_on: date | None = None
    notes: str | None = Field(None, max_length=4000)
    archived: bool | None = None
