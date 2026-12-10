"""What the data-access layer needs from a database session: run one SQL statement in the open transaction.

`smarthive.db.transaction.Transaction` satisfies it, so the repositories and the alert engine do not
depend on who opened the transaction.
"""

from typing import Any, Protocol

from sqlalchemy import CursorResult
from sqlalchemy.sql.elements import TextClause


class Executor(Protocol):
    async def execute(
        self, statement: TextClause, params: dict[str, Any] | None = None
    ) -> CursorResult[Any]: ...
