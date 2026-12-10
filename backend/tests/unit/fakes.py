"""A stand-in for the database session, to test the services without PostgreSQL.

`FakeDb` satisfies `smarthive.db.executor.Executor`. It answers each statement with the rows registered
for the first SQL fragment the statement contains, records every statement it ran, and answers anything
else with no rows. The SQL itself is checked by the integration tests; here what matters is what the
service decides from the answers.
"""

from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from sqlalchemy.sql.elements import TextClause


class FakeRow:
    def __init__(self, values: dict[str, Any]) -> None:
        self._mapping = values

    def __getattr__(self, name: str) -> Any:
        try:
            return self._mapping[name]
        except KeyError:
            raise AttributeError(name) from None


class FakeResult:
    def __init__(self, rows: list[FakeRow], rowcount: int) -> None:
        self._rows = rows
        self.rowcount = rowcount

    def first(self) -> FakeRow | None:
        return self._rows[0] if self._rows else None

    def one(self) -> FakeRow:
        assert len(self._rows) == 1, f"expected one row, got {len(self._rows)}"
        return self._rows[0]

    def all(self) -> list[FakeRow]:
        return list(self._rows)

    def scalar_one(self) -> Any:
        return next(iter(self.one()._mapping.values()))


@dataclass
class Call:
    sql: str
    params: dict[str, Any]


@dataclass
class FakeDb:
    answers: list[tuple[str, list[dict[str, Any]], int | None]] = field(default_factory=list)
    calls: list[Call] = field(default_factory=list)

    def on(self, fragment: str, *rows: dict[str, Any], rowcount: int | None = None) -> "FakeDb":
        """Answer statements that contain `fragment` with `rows` (rowcount defaults to their number)."""
        self.answers.append((fragment, list(rows), rowcount))
        return self

    async def execute(self, statement: TextClause, params: dict[str, Any] | None = None) -> Any:
        sql = " ".join(str(statement).split())
        self.calls.append(Call(sql, dict(params or {})))
        for fragment, rows, rowcount in self.answers:
            if fragment in sql:
                return FakeResult([FakeRow(r) for r in rows], len(rows) if rowcount is None else rowcount)
        return FakeResult([], 0)

    def ran(self, fragment: str) -> list[Call]:
        """The statements run so far that contain `fragment`."""
        return [c for c in self.calls if fragment in c.sql]


@dataclass(frozen=True)
class Who:
    """A caller, as `smarthive.services.Caller` needs it."""

    id: UUID
    role: str = "beekeeper"
