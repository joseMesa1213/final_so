"""What the data-access layer needs from a database session: run one SQL statement in the open transaction.

`smarthive.api.deps.Db` (one transaction per request) satisfies it, so the repositories do not depend on
the HTTP layer.
"""

from typing import Any, Protocol

from sqlalchemy import CursorResult
from sqlalchemy.sql.elements import TextClause


class Executor(Protocol):
    async def execute(
        self, statement: TextClause, params: dict[str, Any] | None = None
    ) -> CursorResult[Any]: ...
