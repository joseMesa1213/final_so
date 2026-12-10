"""Business rules between the routes and the repositories: who may see what, and how results are assembled.

A service takes the session and plain values (never a request) and returns API models, so the routes only
deal with HTTP: parameters, cursors and status codes.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar
from uuid import UUID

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
