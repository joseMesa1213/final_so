"""HTTP for apiaries. The rules live in `smarthive.services.apiaries`, the SQL in `smarthive.repositories`."""

from fastapi import APIRouter

from smarthive.api.deps import ApiaryId, Conn, CurrentUser
from smarthive.api.pagination import Cursor, Limit, decode_uuid_cursor, encode_cursor
from smarthive.schemas.apiaries import Apiary, ApiaryIn, ApiaryPage
from smarthive.services import apiaries as service

router = APIRouter(prefix="/api/v1/apiaries", tags=["apiaries"])


@router.get("", response_model=ApiaryPage, summary="Apiaries the caller may see")
async def list_apiaries(
    conn: Conn, user: CurrentUser, limit: Limit = 50, cursor: Cursor = None
) -> ApiaryPage:
    """A beekeeper sees the apiaries they own; an administrator sees all of them."""
    page = await service.list_visible(conn, user, after=decode_uuid_cursor(cursor), limit=limit)
    next_cursor = encode_cursor(str(page.next_after)) if page.next_after is not None else None
    return ApiaryPage(items=page.items, next_cursor=next_cursor)


@router.post("", response_model=Apiary, status_code=201, summary="Create an apiary owned by the caller")
async def create_apiary(body: ApiaryIn, conn: Conn, user: CurrentUser) -> Apiary:
    return await service.create(conn, user, body)


@router.get("/{apiary_id}", response_model=Apiary, summary="One apiary")
async def get_apiary(apiary_id: ApiaryId, conn: Conn) -> Apiary:
    return await service.get(conn, apiary_id)
