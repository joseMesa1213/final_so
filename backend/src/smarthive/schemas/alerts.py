from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class Alert(BaseModel):
    id: UUID
    hive_id: UUID | None
    node_id: str | None
    rule_id: str
    severity: str
    state: str
    title: str
    details: dict[str, Any]
    opened_at: datetime
    last_seen_at: datetime
    acknowledged_at: datetime | None
    acknowledged_by: UUID | None
    resolved_at: datetime | None
    resolved_by: UUID | None
    resolution_note: str | None


class AlertEvent(BaseModel):
    at: datetime
    kind: str
    actor: UUID | None
    data: dict[str, Any]


class AlertDetail(Alert):
    events: list[AlertEvent]


class AlertPage(BaseModel):
    items: list[Alert]
    next_cursor: str | None


class Resolution(BaseModel):
    note: str | None = Field(None, max_length=2000)


class AlertRule(BaseModel):
    id: str
    enabled: bool
    severity: Literal["info", "warning", "critical"]
    params: dict[str, Any]


class AlertRulePatch(BaseModel):
    enabled: bool | None = None
    severity: Literal["info", "warning", "critical"] | None = None
    params: dict[str, float | int | str] | None = None
