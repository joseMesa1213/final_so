"""GET /api/v1/ws: live updates. The token goes in the first message, never in the URL."""

import asyncio
import contextlib
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from smarthive.api.live import Hub, Subscriber
from smarthive.db.executor import Executor
from smarthive.db.transaction import Transaction
from smarthive.security import InvalidToken, decode_access_token
from smarthive.services import access, users
from smarthive.services.users import User

router = APIRouter()
AUTH_TIMEOUT_S = 10
MAX_HIVES = 200
UNAUTHENTICATED = 4401  # application close codes sit in 4000-4999
SLOW_CLIENT = 4408

T = TypeVar("T")


async def _read(socket: WebSocket, query: Callable[[Executor], Awaitable[T]]) -> T:
    """Run `query` in a short read-only transaction: a socket lives long, its transactions must not."""
    db = Transaction(socket.app.state.engine)
    try:
        return await query(db)
    finally:
        await db.finish(commit=False)


async def _authenticate(socket: WebSocket) -> User | None:
    """The user for a first message {"op": "auth", "token": ...}, else None."""
    try:
        msg = await asyncio.wait_for(socket.receive_json(), AUTH_TIMEOUT_S)
        claims = decode_access_token(socket.app.state.settings.jwt_secret, msg["token"])
        if msg.get("op") != "auth":
            return None
    except (TimeoutError, InvalidToken, KeyError, TypeError, ValueError):
        return None
    return await _read(socket, lambda db: users.get(db, claims.user_id))


async def _visible(socket: WebSocket, user: User, wanted: Any) -> list[str]:
    """The hive ids among `wanted` the user may see. The others are dropped without a word."""
    if not isinstance(wanted, list):
        return []
    try:
        ids = [UUID(str(h)) for h in wanted[:MAX_HIVES]]
    except ValueError:
        return []
    return [str(h) for h in await _read(socket, lambda db: access.hives(db, user, ids))]


async def _pump(socket: WebSocket, sub: Subscriber) -> None:
    while True:
        message = await sub.queue.get()
        await socket.send_json(message)
        if sub.overflowed:  # messages were dropped: close, the client reconnects and refetches
            await socket.close(SLOW_CLIENT)
            return


@router.websocket("/api/v1/ws")
async def live(socket: WebSocket) -> None:
    await socket.accept()
    user = await _authenticate(socket)
    if user is None:
        await socket.close(UNAUTHENTICATED)
        return
    hub: Hub = socket.app.state.hub
    sub = Subscriber(user.role == "admin")
    hub.add(sub)
    pump = asyncio.create_task(_pump(socket, sub))
    try:
        await socket.send_json({"type": "ready"})
        # ponytail: the socket outlives its access token; add a periodic re-auth if that matters
        while not pump.done():
            msg = await socket.receive_json()
            if isinstance(msg, dict) and msg.get("op") == "subscribe":
                sub.hives = set(await _visible(socket, user, msg.get("hives")))
                await socket.send_json({"type": "subscribed", "hives": sorted(sub.hives)})
    except (WebSocketDisconnect, RuntimeError, ValueError):
        pass
    finally:
        hub.remove(sub)
        pump.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await pump
