from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field

EventType = Literal["inspection", "super_added", "super_removed", "harvest", "feeding", "treatment"]


class ManagementEventIn(BaseModel):
    type: EventType
    started_at: AwareDatetime
    ended_at: AwareDatetime | None = None
    data: dict[str, Any] = Field(default_factory=dict, description='For example {"harvest_kg": 8.5}')


class ManagementEvent(ManagementEventIn):
    id: UUID
    hive_id: UUID
    created_by: UUID | None


class Anomaly(BaseModel):
    id: UUID
    hive_id: UUID
    start: datetime
    end: datetime
    score: float
    kind: str | None  # None: a pattern the model could not name; robust-z@1 writes <quantity>_<high|low>
    model: str
    level: Literal["info", "warning"]  # never critical: a warning to review, not an alert to act on


class Prediction(BaseModel):
    hive_id: UUID
    target: str
    made_at: datetime
    horizon_s: float
    p10: float | None
    p50: float | None
    p90: float | None
    model: str
