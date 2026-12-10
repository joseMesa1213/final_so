"""Downloads for researchers (REQ-09), and the stored site weather for chart overlays."""

from typing import Annotated

from fastapi import APIRouter, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import AwareDatetime

from smarthive.api.deps import Conn, HiveId
from smarthive.db.stream import EngineStreamer
from smarthive.schemas.exports import Format, WeatherPoint
from smarthive.services import exports as service

router = APIRouter(tags=["exports"])


def _download(export: service.Export, fmt: Format) -> StreamingResponse:
    media = "text/csv" if fmt == "csv" else "application/x-ndjson"
    return StreamingResponse(
        export.lines,
        media_type=f"{media}; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{export.name}.{fmt}"'},
    )


@router.get("/api/v1/exports/readings", summary="Readings as CSV or JSON Lines, with quality flags")
async def export_readings(
    request: Request,
    conn: Conn,
    hive_id: HiveId,
    quantity: Annotated[str | None, Query(max_length=64)] = None,
    start: AwareDatetime | None = None,
    end: AwareDatetime | None = None,
    include_simulated: bool = False,
    format: Format = "csv",
) -> StreamingResponse:
    export = await service.readings(
        conn,
        EngineStreamer(request.app.state.engine),
        hive_id,
        quantity=quantity,
        start=start,
        end=end,
        simulated=include_simulated,
        fmt=format,
    )
    return _download(export, format)


@router.get("/api/v1/exports/detections", summary="Detection events as CSV or JSON Lines")
async def export_detections(
    request: Request,
    conn: Conn,
    hive_id: HiveId,
    start: AwareDatetime | None = None,
    end: AwareDatetime | None = None,
    include_simulated: bool = False,
    format: Format = "csv",
) -> StreamingResponse:
    export = await service.detections(
        conn,
        EngineStreamer(request.app.state.engine),
        hive_id,
        start=start,
        end=end,
        simulated=include_simulated,
        fmt=format,
    )
    return _download(export, format)


@router.get(
    "/api/v1/hives/{hive_id}/weather",
    response_model=list[WeatherPoint],
    summary="Stored hourly weather at the hive's apiary, for chart overlays",
)
async def hive_weather(
    hive_id: HiveId, conn: Conn, start: AwareDatetime | None = None, end: AwareDatetime | None = None
) -> list[WeatherPoint]:
    return await service.weather(conn, hive_id, start, end)
