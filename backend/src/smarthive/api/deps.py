"""FastAPI dependencies: settings, one transaction per request, and who is calling.

Only HTTP lives here (the bearer token, 401 with its header, 403): the account lookup and the visibility
rules are in `smarthive.services`."""

from collections.abc import AsyncIterator
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from smarthive.api.errors import Problem
from smarthive.config import Settings
from smarthive.db.transaction import Transaction
from smarthive.security import InvalidToken, decode_access_token
from smarthive.services import access, users
from smarthive.services.users import User

_bearer = HTTPBearer(auto_error=False)
_UNAUTHENTICATED = {"WWW-Authenticate": "Bearer"}


def get_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


async def get_db(request: Request) -> AsyncIterator[Transaction]:
    """One transaction per request: it commits when the route returns and rolls back when it raises.

    Used with scope="function" (see `Conn`): the commit happens before the response is sent. With the default
    scope, FastAPI 0.118 and later run this exit code after the response, so a client could get its 201 and
    read the old data with its next request.
    """
    db = Transaction(request.app.state.engine)
    try:
        yield db
    except BaseException:
        await db.finish(commit=False)
        raise
    else:
        await db.finish(commit=True)


Conn = Annotated[Transaction, Depends(get_db, scope="function")]
Config = Annotated[Settings, Depends(get_settings)]


async def current_user(
    conn: Conn,
    settings: Config,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    if credentials is None:
        raise Problem(401, "Not authenticated", headers=_UNAUTHENTICATED)
    try:
        claims = decode_access_token(settings.jwt_secret, credentials.credentials)
    except InvalidToken:
        raise Problem(401, "Invalid or expired token", headers=_UNAUTHENTICATED) from None
    user = await users.get(conn, claims.user_id)
    if user is None:  # the user was deleted after the token was issued
        raise Problem(401, "Invalid or expired token", headers=_UNAUTHENTICATED)
    return user


CurrentUser = Annotated[User, Depends(current_user)]


async def require_admin(user: CurrentUser) -> User:
    if user.role != "admin":
        raise Problem(403, "Administrator role required")
    return user


Admin = Annotated[User, Depends(require_admin)]


async def visible_apiary(conn: Conn, user: CurrentUser, apiary_id: UUID) -> UUID:
    return await access.apiary(conn, user, apiary_id)


async def visible_hive(conn: Conn, user: CurrentUser, hive_id: UUID) -> UUID:
    return await access.hive(conn, user, hive_id)


ApiaryId = Annotated[UUID, Depends(visible_apiary)]
HiveId = Annotated[UUID, Depends(visible_hive)]
