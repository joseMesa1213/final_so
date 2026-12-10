from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class Me(BaseModel):
    id: UUID
    email: str
    display_name: str
    role: str
    notify_email: bool
    ntfy_topic: str | None


class MePatch(BaseModel):
    display_name: str | None = Field(None, min_length=1, max_length=200)
    notify_email: bool | None = None
    ntfy_topic: str | None = Field(None, max_length=200, description="Empty string turns ntfy off")


class Notification(BaseModel):
    id: int
    alert_id: UUID
    hive_id: UUID | None
    severity: str
    title: str
    alert_state: str
    created_at: datetime
    read_at: datetime | None


class NotificationPage(BaseModel):
    items: list[Notification]
    next_cursor: str | None
    unread: int  # all of the caller's unread, not only this page
