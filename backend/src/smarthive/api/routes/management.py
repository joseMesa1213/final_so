"""The beekeeper's log, and the anomaly windows and predictions that ML jobs write (see smarthive.jobs.ml)."""

from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import AwareDatetime

from smarthive.api.deps import Conn, CurrentUser, HiveId
from smarthive.schemas.management import Anomaly, ManagementEvent, ManagementEventIn, Prediction
from smarthive.services import management as service

router = APIRouter(tags=["management"])

Limit = Annotated[int, Query(ge=1, le=200)]


@router.post(
    "/api/v1/hives/{hive_id}/management-events",
    response_model=ManagementEvent,
    status_code=201,
    summary="Log an inspection, harvest, feeding or treatment",
)
async def log_event(
    hive_id: HiveId, body: ManagementEventIn, conn: Conn, user: CurrentUser
) -> ManagementEvent:
    return await service.log_event(conn, hive_id, user.id, body)


@router.get(
    "/api/v1/hives/{hive_id}/management-events",
    response_model=list[ManagementEvent],
    summary="Logged events that overlap the range, newest first",
)
async def list_events(
    hive_id: HiveId,
    conn: Conn,
    start: AwareDatetime | None = None,
    end: AwareDatetime | None = None,
    limit: Limit = 50,
) -> list[ManagementEvent]:
    return await service.events(conn, hive_id, start, end, limit)


@router.get(
    "/api/v1/hives/{hive_id}/anomalies",
    response_model=list[Anomaly],
    summary="Anomaly windows that overlap the range, newest first",
)
async def list_anomalies(
    hive_id: HiveId,
    conn: Conn,
    start: AwareDatetime | None = None,
    end: AwareDatetime | None = None,
    limit: Limit = 100,
) -> list[Anomaly]:
    return await service.anomalies(conn, hive_id, start, end, limit)


@router.get(
    "/api/v1/hives/{hive_id}/predictions",
    response_model=list[Prediction],
    summary="The latest prediction per target, as a p10 to p90 range",
)
async def latest_predictions(
    hive_id: HiveId, conn: Conn, target: Annotated[str | None, Query(max_length=64)] = None
) -> list[Prediction]:
    return await service.latest_predictions(conn, hive_id, target)
