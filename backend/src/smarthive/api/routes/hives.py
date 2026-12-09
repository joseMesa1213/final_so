"""HTTP for hives. The rules live in `smarthive.services.hives`, the SQL in `smarthive.repositories.hives`."""

from fastapi import APIRouter

from smarthive.api.deps import ApiaryId, Conn, CurrentUser, HiveId
from smarthive.api.errors import Problem
from smarthive.api.pagination import Cursor, Limit, decode_uuid_cursor, encode_cursor
from smarthive.schemas.hives import Hive, HiveIn, HivePage, HivePatch, HiveStatus, HiveStatusPage
from smarthive.services import hives as service

router = APIRouter(tags=["hives"])


@router.get("/api/v1/apiaries/{apiary_id}/hives", response_model=HivePage, summary="Hives of an apiary")
async def list_hives(
    apiary_id: ApiaryId, conn: Conn, include_archived: bool = False, limit: Limit = 50, cursor: Cursor = None
) -> HivePage:
    page = await service.list_in_apiary(
        conn, apiary_id, include_archived=include_archived, after=decode_uuid_cursor(cursor), limit=limit
    )
    next_cursor = encode_cursor(str(page.next_after)) if page.next_after is not None else None
    return HivePage(items=page.items, next_cursor=next_cursor)


@router.post("/api/v1/apiaries/{apiary_id}/hives", response_model=Hive, status_code=201, summary="Add a hive")
async def create_hive(apiary_id: ApiaryId, body: HiveIn, conn: Conn) -> Hive:
    return await service.create(conn, apiary_id, body)


@router.get("/api/v1/hives/{hive_id}", response_model=Hive, summary="One hive")
async def get_hive(hive_id: HiveId, conn: Conn) -> Hive:
    return await service.get(conn, hive_id)


@router.patch("/api/v1/hives/{hive_id}", response_model=Hive, summary="Edit or archive a hive")
async def patch_hive(hive_id: HiveId, body: HivePatch, conn: Conn) -> Hive:
    changes = body.model_dump(exclude_unset=True)
    if changes.get("name", "x") is None or changes.get("archived", False) is None:
        raise Problem(422, "name and archived cannot be null")
    return await service.update(conn, hive_id, changes)


@router.get(
    "/api/v1/hives", response_model=HiveStatusPage, summary="Every hive you can see, with live status"
)
async def list_all_hives(
    conn: Conn, user: CurrentUser, include_archived: bool = False, limit: Limit = 50, cursor: Cursor = None
) -> HiveStatusPage:
    page = await service.list_status(
        conn, user, include_archived=include_archived, after=decode_uuid_cursor(cursor), limit=limit
    )
    next_cursor = encode_cursor(str(page.next_after)) if page.next_after is not None else None
    return HiveStatusPage(items=page.items, next_cursor=next_cursor)


@router.get("/api/v1/hives/{hive_id}/latest", response_model=HiveStatus, summary="Hive with its live status")
async def hive_latest(hive_id: HiveId, conn: Conn) -> HiveStatus:
    return await service.status_of(conn, hive_id)
