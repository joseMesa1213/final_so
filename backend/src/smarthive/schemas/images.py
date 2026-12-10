from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class Image(BaseModel):
    id: UUID
    node_id: str
    hive_id: UUID | None
    captured_at: datetime
    clock_synced: bool
    reason: str
    sha256: str
    bytes: int
    width: int | None
    height: int | None
    objects: list[dict[str, Any]]


class ImagePage(BaseModel):
    items: list[Image]
    next_cursor: str | None
