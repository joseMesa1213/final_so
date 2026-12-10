"""Downloads for researchers (REQ-09) as CSV or JSON Lines, and the stored site weather for chart overlays.

A download says in its header which nodes it comes from and whether they are simulated, so a file of
simulated data can never pass for real data.
"""

import csv
import io
import json
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from smarthive.db.executor import Executor, Streamer
from smarthive.repositories import exports as repo
from smarthive.schemas.exports import Format, WeatherPoint
from smarthive.services import window

CHUNK_ROWS = 2000
EXPORT_DAYS = 30  # default range of a download
WEATHER_DAYS = 7  # default range of the weather overlay
WEATHER_MAX_POINTS = 5000


@dataclass(frozen=True)
class Export:
    lines: AsyncIterator[str]  # the file, produced lazily; it opens its own connection when first read
    name: str  # a file name without extension


async def readings(
    db: Executor,
    streamer: Streamer,
    hive_id: UUID,
    *,
    quantity: str | None,
    start: datetime | None,
    end: datetime | None,
    simulated: bool,
    fmt: Format,
) -> Export:
    return await _export(db, streamer, repo.READINGS, hive_id, start, end, simulated, fmt, {"q": quantity})


async def detections(
    db: Executor,
    streamer: Streamer,
    hive_id: UUID,
    *,
    start: datetime | None,
    end: datetime | None,
    simulated: bool,
    fmt: Format,
) -> Export:
    return await _export(db, streamer, repo.DETECTIONS, hive_id, start, end, simulated, fmt, {})


async def weather(
    db: Executor, hive_id: UUID, start: datetime | None, end: datetime | None
) -> list[WeatherPoint]:
    start, end = window(start, end, days=WEATHER_DAYS)
    return [
        WeatherPoint(**r._mapping) for r in await repo.weather(db, hive_id, start, end, WEATHER_MAX_POINTS)
    ]


async def _export(
    db: Executor,
    streamer: Streamer,
    data: repo.Dataset,
    hive_id: UUID,
    start: datetime | None,
    end: datetime | None,
    simulated: bool,
    fmt: Format,
    extra: dict[str, Any],
) -> Export:
    start, end = window(start, end, days=EXPORT_DAYS)
    nodes = await repo.sources(db, data, hive_id, start, end, simulated)
    meta = {
        "hive_id": str(hive_id),
        "nodes": ",".join(n.node_id for n in nodes) or "none",
        "simulated": _simulated([n.is_simulated for n in nodes]),
        "from": start.isoformat(),
        "to": end.isoformat(),
        "generated": datetime.now(UTC).isoformat(),
    }
    params = {"h": hive_id, "s": start, "e": end, "sim": simulated, **extra}
    chunks = repo.rows(streamer, data, params, CHUNK_ROWS)
    return Export(_lines(chunks, fmt, meta), f"{data.name}-{str(hive_id)[:8]}")


def _simulated(flags: Sequence[bool]) -> str:
    if flags and all(flags):
        return "yes"
    return "mixed" if any(flags) else "no"


def _cell(v: Any) -> Any:
    return v.isoformat() if isinstance(v, datetime) else v


async def _lines(
    chunks: AsyncIterator[Sequence[Any]], fmt: Format, meta: dict[str, Any]
) -> AsyncIterator[str]:
    """The header (# lines in CSV, a first {"meta": ...} object in JSON Lines), then one piece per chunk."""
    if fmt == "csv":
        yield "".join(f"# {k}: {v}\n" for k, v in meta.items())
    else:
        yield json.dumps({"meta": meta}) + "\n"
    header_done = False
    async for chunk in chunks:
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        for row in chunk:
            values = {k: _cell(v) for k, v in row._mapping.items()}
            if fmt == "jsonl":
                out.write(json.dumps(values, default=str) + "\n")
                continue
            if not header_done:
                writer.writerow(values)
                header_done = True
            writer.writerow(values.values())
        yield out.getvalue()
