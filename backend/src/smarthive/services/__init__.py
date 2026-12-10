"""Business rules between the routes and the repositories: who may see what, and how results are assembled.

A service takes the session and plain values (never a request) and returns API models, so the routes only
deal with HTTP: parameters, cursors and status codes.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Generic, Protocol, TypeVar
from uuid import UUID

from smarthive.services.errors import Invalid

T = TypeVar("T")


class Caller(Protocol):
    """The authenticated user, as far as the services need it.

    `smarthive.services.users.User` satisfies it.
    """

    @property
    def id(self) -> UUID: ...

    @property
    def role(self) -> str: ...


def is_admin(caller: Caller) -> bool:
    return caller.role == "admin"


@dataclass(frozen=True)
class Page(Generic[T]):
    """One page of a keyset-paginated list, and whether another page follows it."""

    items: list[T]
    has_more: bool


def paginate(fetched: Sequence[T], limit: int) -> Page[T]:
    """`fetched` holds up to `limit + 1` items: the extra one only says that another page exists."""
    return Page(list(fetched[:limit]), len(fetched) > limit)


def window(start: datetime | None, end: datetime | None, days: int) -> tuple[datetime, datetime]:
    """A time range [start, end): `end` defaults to now and `start` to `days` before `end`."""
    end = end or datetime.now(UTC)
    start = start or end - timedelta(days=days)
    if start.tzinfo is None or end.tzinfo is None:
        raise Invalid("start and end need a timezone offset")
    if start >= end:
        raise Invalid("start must be before end")
    return start, end
