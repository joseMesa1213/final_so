"""SQL for the research downloads (readings and detection events) and the stored site weather."""

from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Row, text

from smarthive.db.executor import Executor, Streamer


@dataclass(frozen=True)
class Dataset:
    """One downloadable table: its file name, the query of its rows, and where its time comes from."""

    name: str
    table: str
    time_column: str
    rows_sql: str


# `nodes.is_simulated` decides: simulated rows only come out when the caller asks for them.
READINGS = Dataset(
    "readings",
    "readings",
    "ts",
    "SELECT r.ts, r.node_id, r.quantity, r.value, r.quality, r.clock_synced FROM readings r "
    "JOIN nodes n ON n.id = r.node_id WHERE r.hive_id = :h AND r.ts >= :s AND r.ts < :e "
    "AND (CAST(:q AS text) IS NULL OR r.quantity = :q) AND (:sim OR NOT n.is_simulated) "
    "ORDER BY r.ts, r.quantity",
)
DETECTIONS = Dataset(
    "detections",
    "detection_events",
    "first_seen",
    "SELECT d.first_seen, d.last_seen, d.node_id, d.type, d.cls, d.max_conf, d.frames_positive, "
    "d.frames_window, d.episode_id, d.image_id FROM detection_events d JOIN nodes n ON n.id = d.node_id "
    "WHERE d.hive_id = :h AND d.first_seen >= :s AND d.first_seen < :e AND (:sim OR NOT n.is_simulated) "
    "ORDER BY d.first_seen, d.msg_id",
)
_SOURCES = (
    "SELECT DISTINCT {t}.node_id, n.is_simulated FROM {t} JOIN nodes n ON n.id = {t}.node_id "
    "WHERE {t}.hive_id = :h AND {t}.{c} >= :s AND {t}.{c} < :e AND (:sim OR NOT n.is_simulated) ORDER BY 1"
)


async def sources(
    db: Executor, data: Dataset, hive_id: UUID, start: datetime, end: datetime, simulated: bool
) -> Sequence[Row[Any]]:
    """node_id and is_simulated of every node that has rows of `data` in the range."""
    sql = _SOURCES.format(t=data.table, c=data.time_column)  # names from the Dataset constants only
    return (await db.execute(text(sql), {"h": hive_id, "s": start, "e": end, "sim": simulated})).all()


def rows(
    streamer: Streamer,
    data: Dataset,
    params: dict[str, Any],
    chunk: int,
) -> AsyncIterator[Sequence[Row[Any]]]:
    """`params`: h, s, e and sim, plus q for READINGS."""
    return streamer.chunks(text(data.rows_sql), params, chunk)


async def weather(
    db: Executor, hive_id: UUID, start: datetime, end: datetime, limit: int
) -> Sequence[Row[Any]]:
    """Hourly weather at the hive's apiary, oldest first."""
    return (
        await db.execute(
            text(
                "SELECT w.ts, w.temp_c, w.rh_pct, w.precip_mm, w.wind_ms, w.radiation_wm2 FROM weather w "
                "JOIN hives h ON h.apiary_id = w.apiary_id WHERE h.id = :h AND w.ts >= :s AND w.ts < :e "
                "ORDER BY w.ts LIMIT :n"
            ),
            {"h": hive_id, "s": start, "e": end, "n": limit},
        )
    ).all()
