"""What the data-access layer needs from a database session: run one SQL statement in the open transaction.

`smarthive.db.transaction.Transaction` satisfies it, so the repositories and the alert engine do not
depend on who opened the transaction.
"""

from collections.abc import AsyncIterator, Sequence
from typing import Any, Protocol

from sqlalchemy import CursorResult, Row
from sqlalchemy.sql.elements import TextClause


class Executor(Protocol):
    async def execute(
        self, statement: TextClause, params: dict[str, Any] | None = None
    ) -> CursorResult[Any]: ...


class Streamer(Protocol):
    """Run one query and hand its rows over in chunks, without holding the whole result in memory.

    `smarthive.db.stream.EngineStreamer` satisfies it. Unlike an Executor it is not tied to the request's
    transaction: a streamed download goes on after the request handler has returned.
    """

    def chunks(
        self, statement: TextClause, params: dict[str, Any], size: int
    ) -> AsyncIterator[Sequence[Row[Any]]]: ...
