"""The beekeeper's log, and the anomaly windows and predictions that ML jobs write (see smarthive.jobs.ml)."""

from datetime import datetime
from uuid import UUID, uuid4

from smarthive.db.executor import Executor
from smarthive.repositories import management as repo
from smarthive.schemas.management import Anomaly, ManagementEvent, ManagementEventIn, Prediction
from smarthive.services import window
from smarthive.services.errors import Invalid

EVENTS_DAYS = 90  # default range of the log
ANOMALIES_DAYS = 30  # default range of the anomaly windows


async def log_event(db: Executor, hive_id: UUID, user_id: UUID, event: ManagementEventIn) -> ManagementEvent:
    if event.ended_at is not None and event.ended_at < event.started_at:
        raise Invalid("ended_at must not be before started_at")
    event_id = uuid4()
    await repo.insert_event(db, event_id, hive_id, user_id, event.model_dump())
    return ManagementEvent(id=event_id, hive_id=hive_id, created_by=user_id, **event.model_dump())


async def events(
    db: Executor, hive_id: UUID, start: datetime | None, end: datetime | None, limit: int
) -> list[ManagementEvent]:
    start, end = window(start, end, days=EVENTS_DAYS)
    return [ManagementEvent(**r._mapping) for r in await repo.events(db, hive_id, start, end, limit)]


async def anomalies(
    db: Executor, hive_id: UUID, start: datetime | None, end: datetime | None, limit: int
) -> list[Anomaly]:
    start, end = window(start, end, days=ANOMALIES_DAYS)
    return [Anomaly(**r._mapping) for r in await repo.anomalies(db, hive_id, start, end, limit)]


async def latest_predictions(db: Executor, hive_id: UUID, target: str | None) -> list[Prediction]:
    return [Prediction(**r._mapping) for r in await repo.latest_predictions(db, hive_id, target)]
