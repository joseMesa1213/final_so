from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field

NodeId = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9-]{1,62}$")]


class Node(BaseModel):
    id: str
    simulated: bool
    status: str
    last_seen_at: datetime | None
    registered_at: datetime
    has_token: bool
    hive_id: UUID | None


class NodeIn(BaseModel):
    id: NodeId


class IssuedToken(BaseModel):
    node_id: str
    device_token: str  # shown once; only its hash is stored


class Assignment(BaseModel):
    hive_id: UUID
    valid_from: datetime | None = None  # default: now. Readings from this moment on belong to the hive.
