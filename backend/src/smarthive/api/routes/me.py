from fastapi import APIRouter

from smarthive.api.deps import Conn, CurrentUser
from smarthive.api.errors import Problem
from smarthive.api.pagination import Cursor, Limit, decode_cursor, encode_cursor
from smarthive.schemas.me import Me, MePatch, NotificationPage
from smarthive.services import me as service

router = APIRouter(prefix="/api/v1", tags=["me"])


@router.get("/me", response_model=Me, summary="The signed-in user")
async def me(user: CurrentUser) -> Me:
    return service.profile(user)


@router.patch("/me", response_model=Me, summary="Change your name and notification channels")
async def patch_me(body: MePatch, conn: Conn, user: CurrentUser) -> Me:
    return await service.update(conn, user, body.model_dump(exclude_unset=True))


@router.get(
    "/me/notifications",
    response_model=NotificationPage,
    summary="Your in-app notifications (the inbox), newest first",
)
async def list_notifications(
    conn: Conn, user: CurrentUser, unread: bool = False, limit: Limit = 50, cursor: Cursor = None
) -> NotificationPage:
    value = decode_cursor(cursor)
    try:
        after = None if value is None else int(value)
    except ValueError:
        raise Problem(400, "Invalid cursor") from None
    page, count = await service.inbox(conn, user.id, unread=unread, after=after, limit=limit)
    return NotificationPage(
        items=page.items,
        next_cursor=encode_cursor(str(page.items[-1].id)) if page.has_more else None,
        unread=count,
    )


@router.post("/me/notifications/read-all", status_code=204, summary="Mark every notification as read")
async def read_all(conn: Conn, user: CurrentUser) -> None:
    await service.read_all(conn, user.id)


@router.post("/me/notifications/{notification_id}/read", status_code=204, summary="Mark one as read")
async def read_one(notification_id: int, conn: Conn, user: CurrentUser) -> None:
    await service.read_one(conn, user.id, notification_id)
