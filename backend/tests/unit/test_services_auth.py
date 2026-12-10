"""Sessions: rotation of the refresh token, and what happens when a spent one comes back."""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest

from smarthive.config import Settings
from smarthive.security import hash_password, hash_refresh_token
from smarthive.services import auth
from smarthive.services.errors import Unauthorized
from tests.unit.fakes import FakeDb

SETTINGS = Settings(jwt_secret="unit-test-secret-of-enough-length-0123456789")
LOCK = "FOR UPDATE OF t"


def _token(user: UUID, *, revoked: bool = False, expired: bool = False) -> dict[str, Any]:
    now = datetime.now(UTC)
    return {
        "id": uuid4(),
        "user_id": user,
        "expires_at": now - timedelta(seconds=1) if expired else now + timedelta(days=1),
        "revoked_at": now if revoked else None,
        "role": "beekeeper",
    }


async def test_a_valid_refresh_token_is_spent_and_replaced() -> None:
    user = uuid4()
    old = _token(user)
    db = FakeDb().on(LOCK, old)
    session = await auth.refresh(db, SETTINGS, "old-token")
    assert session is not None and session.access_token
    (issued,) = db.ran("INSERT INTO refresh_tokens")
    assert issued.params["u"] == user
    assert issued.params["h"] == hash_refresh_token(session.refresh_token)  # only the hash is stored
    (spent,) = db.ran("replaced_by")
    assert spent.params == {"n": issued.params["id"], "id": old["id"]}


async def test_a_reused_refresh_token_closes_every_session_of_its_user() -> None:
    user = uuid4()
    db = FakeDb().on(LOCK, _token(user, revoked=True))
    assert await auth.refresh(db, SETTINGS, "leaked-token") is None
    (revoke,) = db.ran("WHERE user_id = :u AND revoked_at IS NULL")
    assert revoke.params == {"u": user}
    assert not db.ran("INSERT")


@pytest.mark.parametrize("token,row", [(None, None), ("unknown", None), ("old", "expired")])
async def test_a_missing_unknown_or_expired_token_issues_nothing(token: str | None, row: str | None) -> None:
    db = FakeDb()
    if row:
        db.on(LOCK, _token(uuid4(), expired=True))
    assert await auth.refresh(db, SETTINGS, token) is None
    assert not db.ran("INSERT") and not db.ran("UPDATE refresh_tokens")


async def test_an_unknown_email_costs_the_same_hashing_as_a_wrong_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[str | None] = []

    def verify(password: str, password_hash: str | None) -> bool:
        seen.append(password_hash)
        return False

    monkeypatch.setattr(auth, "verify_password", verify)
    with pytest.raises(Unauthorized, match="Invalid email or password"):
        await auth.login(FakeDb(), SETTINGS, "nobody@example.com", "x")
    assert seen == [None]  # still called: the hashing work does not tell who exists


async def test_a_good_password_opens_a_session() -> None:
    user = uuid4()
    db = FakeDb().on("FROM users", {"id": user, "password_hash": hash_password("s3cret"), "role": "admin"})
    with pytest.raises(Unauthorized):
        await auth.login(db, SETTINGS, "a@b.c", "wrong")
    assert not db.ran("INSERT")
    session = await auth.login(db, SETTINGS, "a@b.c", "s3cret")
    assert session.expires_in == SETTINGS.access_token_minutes * 60
    assert len(db.ran("INSERT INTO refresh_tokens")) == 1


async def test_logout_without_a_cookie_touches_nothing() -> None:
    db = FakeDb()
    await auth.logout(db, None)
    assert not db.calls
