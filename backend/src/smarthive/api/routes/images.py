"""Image upload from the nodes (device token) and the gallery for the dashboard (user token)."""

from datetime import datetime
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from smarthive.api.deps import Config, Conn, CurrentUser, HiveId
from smarthive.api.errors import Problem
from smarthive.api.pagination import Cursor, Limit, decode_cursor, encode_cursor
from smarthive.media.thumbnails import WIDTHS
from smarthive.schemas.images import Image, ImagePage
from smarthive.services import images as service

router = APIRouter(tags=["images"])
_bearer = HTTPBearer(auto_error=False)


async def device_node(
    conn: Conn, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]
) -> str:
    """The node a device token belongs to."""
    if credentials is None:
        raise Problem(401, "Not authenticated", headers={"WWW-Authenticate": "Bearer"})
    node = await service.device_node(conn, credentials.credentials)
    if node is None:
        raise Problem(401, "Invalid device token", headers={"WWW-Authenticate": "Bearer"})
    return node


@router.post("/device/v1/images", status_code=201, summary="Upload an image (device token)")
async def upload_image(
    node: Annotated[str, Depends(device_node)],
    settings: Config,
    conn: Conn,
    meta: Annotated[str, Form()],
    file: Annotated[UploadFile, File()],
) -> JSONResponse:
    data = await file.read(settings.image_max_bytes + 1)
    done = await service.upload(
        conn, Path(settings.image_dir), node, meta, file.content_type, data, settings.image_max_bytes
    )
    return JSONResponse({"image_id": str(done.image_id)}, status_code=201 if done.created else 200)


def _after(cursor: str | None) -> tuple[datetime, UUID] | None:
    if (raw := decode_cursor(cursor)) is None:
        return None
    try:
        ts, i = raw.split("|")
        return datetime.fromisoformat(ts), UUID(i)
    except ValueError:
        raise Problem(400, "Invalid cursor") from None


@router.get("/api/v1/hives/{hive_id}/images", response_model=ImagePage, summary="Image gallery of a hive")
async def hive_images(
    hive_id: HiveId,
    conn: Conn,
    reason: str | None = None,
    start: Annotated[datetime | None, Query(alias="from")] = None,
    end: Annotated[datetime | None, Query(alias="to")] = None,
    limit: Limit = 50,
    cursor: Cursor = None,
) -> ImagePage:
    page = await service.gallery(
        conn, hive_id, reason=reason, start=start, end=end, after=_after(cursor), limit=limit
    )
    last = page.items[-1] if page.items else None
    return ImagePage(
        items=page.items,
        next_cursor=encode_cursor(f"{last.captured_at.isoformat()}|{last.id}")
        if last is not None and page.has_more
        else None,
    )


@router.get("/api/v1/hives/{hive_id}/images/latest", response_model=Image, summary="Most recent image")
async def latest_image(hive_id: HiveId, conn: Conn) -> Image:
    return await service.latest(conn, hive_id)


@router.get("/api/v1/images/{image_id}", response_model=Image, summary="Image metadata")
async def get_image(image_id: UUID, conn: Conn, user: CurrentUser) -> Image:
    return await service.get(conn, user, image_id)


@router.get("/api/v1/images/{image_id}/file", summary="The image (JPEG or PNG; smaller copies are JPEG)")
async def image_file(
    image_id: UUID,
    conn: Conn,
    user: CurrentUser,
    settings: Config,
    w: Annotated[int | None, Query(description=f"Width of a smaller copy: one of {WIDTHS}")] = None,
) -> FileResponse:
    found = await service.file(conn, user, image_id, Path(settings.image_dir), w)
    return FileResponse(
        found.path, media_type=found.media_type, headers={"Cache-Control": "private, max-age=86400"}
    )
