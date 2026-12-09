"""Business rules between the routes and the repositories: who may see what, and how results are assembled.

A service takes the session and plain values (never a request) and returns API models, so the routes only
deal with HTTP: parameters, cursors and status codes.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar
from uuid import UUID

T = TypeVar("T")


class Caller(Protocol):
    """The authenticated user, as far as the services need it (`smarthive.api.deps.User` satisfies it)."""

    @property
    def id(self) -> UUID: ...

    @property
    def role(self) -> str: ...


def is_admin(caller: Caller) -> bool:
    return caller.role == "admin"


@dataclass(frozen=True)
class Page(Generic[T]):
    """One page of a keyset-paginated list: the items and the id to continue after, if there is more."""

    items: list[T]
    next_after: UUID | None


def paginate(fetched: Sequence[T], limit: int, key: Callable[[T], UUID]) -> Page[T]:
    """`fetched` holds up to `limit + 1` items: the extra one only says that another page exists."""
    page = list(fetched[:limit])
    return Page(page, key(page[-1]) if len(fetched) > limit else None)
