from uuid import UUID

from pydantic import BaseModel, Field


class Apiary(BaseModel):
    id: UUID
    owner_id: UUID
    name: str
    lat: float | None
    lon: float | None
    timezone: str


class ApiaryPage(BaseModel):
    items: list[Apiary]
    next_cursor: str | None


class ApiaryIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)
    timezone: str = Field("America/Panama", max_length=64)
