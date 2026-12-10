from datetime import datetime
from typing import Literal

from pydantic import BaseModel

Format = Literal["csv", "jsonl"]


class WeatherPoint(BaseModel):
    ts: datetime
    temp_c: float | None
    rh_pct: float | None
    precip_mm: float | None
    wind_ms: float | None
    radiation_wm2: float | None
