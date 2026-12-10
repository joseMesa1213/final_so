"""Sessions: login, refresh and logout. The access token is a short-lived JWT; the refresh token is opaque.

Only the refresh token's hash is stored, it is rotated on every use, and a token used twice means it
leaked, so every session of that user is closed. Cookies, client addresses and the login rate limit are
HTTP matters and stay in the route.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from smarthive.config import Settings
from smarthive.db.executor import Executor
from smarthive.repositories import refresh_tokens as tokens
from smarthive.repositories import users
from smarthive.security import create_access_token, hash_refresh_token, new_refresh_token, verify_password
from smarthive.services.errors import Unauthorized


@dataclass(frozen=True)
class Session:
    access_token: str
    expires_in: int  # seconds
    refresh_token: str  # the raw value, for the cookie; never stored


async def login(db: Executor, settings: Settings, email: str, password: str) -> Session:
    row = await users.credentials(db, email)
    # one answer for "no such user" and "wrong password", and the same amount of hashing work for both
    if not verify_password(password, row.password_hash if row else None) or row is None:
        raise Unauthorized("Invalid email or password")
    session, _ = await _issue(db, settings, row.id, row.role)
    return session


async def refresh(db: Executor, settings: Settings, refresh_token: str | None) -> Session | None:
    """A new session in exchange for a valid refresh token, which is spent; None when it is not valid.

    It returns None instead of raising: raising rolls the transaction back, and the revocation after a
    reused token has to be committed.
    """
    if not refresh_token:
        return None
    row = await tokens.lock_by_hash(db, hash_refresh_token(refresh_token))
    if row is None:
        return None
    if row.revoked_at is not None:
        await tokens.revoke_all(db, row.user_id)
        return None
    if row.expires_at <= datetime.now(UTC):
        return None
    session, new_id = await _issue(db, settings, row.user_id, row.role)
    await tokens.mark_replaced(db, row.id, new_id)
    return session


async def logout(db: Executor, refresh_token: str | None) -> None:
    if refresh_token:
        await tokens.revoke_by_hash(db, hash_refresh_token(refresh_token))


async def _issue(db: Executor, settings: Settings, user_id: UUID, role: str) -> tuple[Session, UUID]:
    token, digest = new_refresh_token()
    token_id = uuid4()
    expires_at = datetime.now(UTC) + timedelta(days=settings.refresh_token_days)
    await tokens.insert(db, token_id, user_id, digest, expires_at)
    access = create_access_token(settings.jwt_secret, user_id, role, settings.access_token_minutes)
    return Session(access, settings.access_token_minutes * 60, token), token_id
