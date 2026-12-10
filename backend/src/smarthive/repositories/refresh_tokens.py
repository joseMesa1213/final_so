"""SQL for refresh tokens: only their hash is stored, and each one points to the token that replaced it."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Row, text

from smarthive.db.executor import Executor


async def insert(db: Executor, token_id: UUID, user_id: UUID, token_hash: str, expires_at: datetime) -> None:
    await db.execute(
        text("INSERT INTO refresh_tokens (id, user_id, token_hash, expires_at) VALUES (:id, :u, :h, :exp)"),
        {"id": token_id, "u": user_id, "h": token_hash, "exp": expires_at},
    )


async def lock_by_hash(db: Executor, token_hash: str) -> Row[Any] | None:
    """id, user_id, expires_at, revoked_at and the user's role. The row stays locked until the transaction
    ends, so two refreshes with the same token cannot both rotate it."""
    return (
        await db.execute(
            text(
                "SELECT t.id, t.user_id, t.expires_at, t.revoked_at, u.role FROM refresh_tokens t "
                "JOIN users u ON u.id = t.user_id WHERE t.token_hash = :h FOR UPDATE OF t"
            ),
            {"h": token_hash},
        )
    ).first()


async def revoke_all(db: Executor, user_id: UUID) -> None:
    await db.execute(
        text("UPDATE refresh_tokens SET revoked_at = now() WHERE user_id = :u AND revoked_at IS NULL"),
        {"u": user_id},
    )


async def mark_replaced(db: Executor, token_id: UUID, new_id: UUID) -> None:
    await db.execute(
        text("UPDATE refresh_tokens SET revoked_at = now(), replaced_by = :n WHERE id = :id"),
        {"n": new_id, "id": token_id},
    )


async def revoke_by_hash(db: Executor, token_hash: str) -> None:
    await db.execute(
        text("UPDATE refresh_tokens SET revoked_at = now() WHERE token_hash = :h AND revoked_at IS NULL"),
        {"h": token_hash},
    )
