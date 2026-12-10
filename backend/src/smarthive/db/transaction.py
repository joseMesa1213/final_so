"""One database transaction, opened on first use and closed with `finish`.

The API opens one per request (`smarthive.api.deps.get_db`); the alert worker and the notification sender
open one per rule and per notification. It satisfies `smarthive.db.executor.Executor`, so the code that only
runs SQL is typed against that protocol and does not depend on who opened the transaction.
"""

from typing import Any

from sqlalchemy import CursorResult
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine
from sqlalchemy.sql.elements import TextClause


class Transaction:
    """A transaction that takes a connection only when the first statement runs.

    Requests that fail before they need the database (no token, invalid body) never take a connection,
    so unauthenticated traffic cannot drain the pool.
    """

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine
        self._conn: AsyncConnection | None = None

    async def execute(self, statement: TextClause, params: dict[str, Any] | None = None) -> CursorResult[Any]:
        if self._conn is None:
            self._conn = await self._engine.connect()
            await self._conn.begin()
        return await self._conn.execute(statement, params)

    async def finish(self, commit: bool) -> None:
        if self._conn is None:
            return
        try:
            await (self._conn.commit() if commit else self._conn.rollback())
        finally:
            await self._conn.close()
