"""SQL for reading alerts, their event log and the rule settings. State changes go through
`smarthive.alerts.store.transition`, shared with the alert engine."""

from collections.abc import Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Row, text

from smarthive.db.executor import Executor

_COLUMNS = (
    "a.id, a.hive_id, a.node_id, a.rule_id, a.severity, a.state, a.title, a.details, a.opened_at, "
    "a.last_seen_at, a.acknowledged_at, a.acknowledged_by, a.resolved_at, a.resolved_by, a.resolution_note"
)
# Beekeepers see alerts of their own hives; alerts with no hive are for administrators.
_VISIBLE = "(:admin OR ap.owner_id = :me)"
_FROM = "alerts a LEFT JOIN hives h ON h.id = a.hive_id LEFT JOIN apiaries ap ON ap.id = h.apiary_id"
_RULE_COLUMNS = "id, enabled, severity, params"


async def list_visible(
    db: Executor,
    *,
    admin: bool,
    owner_id: UUID,
    state: str | None,
    severity: str | None,
    hive_id: UUID | None,
    after_ts: datetime | None,
    after_id: UUID | None,
    limit: int,
) -> Sequence[Row[Any]]:
    """Newest first; keyset on (opened_at, id) so pages never repeat or skip an alert."""
    return (
        await db.execute(
            text(
                f"SELECT {_COLUMNS} FROM {_FROM} WHERE {_VISIBLE} "
                "AND (CAST(:state AS text) IS NULL OR a.state = :state) "
                "AND (CAST(:sev AS text) IS NULL OR a.severity = :sev) "
                "AND (CAST(:hive AS uuid) IS NULL OR a.hive_id = :hive) "
                "AND (CAST(:ts AS timestamptz) IS NULL "
                "OR (a.opened_at, a.id) < (CAST(:ts AS timestamptz), CAST(:aid AS uuid))) "
                "ORDER BY a.opened_at DESC, a.id DESC LIMIT :n"
            ),
            {
                "admin": admin,
                "me": owner_id,
                "state": state,
                "sev": severity,
                "hive": hive_id,
                "ts": after_ts,
                "aid": after_id,
                "n": limit,
            },
        )
    ).all()


async def get_visible(db: Executor, alert_id: UUID, *, admin: bool, owner_id: UUID) -> Row[Any] | None:
    return (
        await db.execute(
            text(f"SELECT {_COLUMNS} FROM {_FROM} WHERE a.id = :id AND {_VISIBLE}"),
            {"id": alert_id, "admin": admin, "me": owner_id},
        )
    ).first()


async def events(db: Executor, alert_id: UUID) -> Sequence[Row[Any]]:
    return (
        await db.execute(
            text("SELECT at, kind, actor, data FROM alert_events WHERE alert_id = :id ORDER BY id"),
            {"id": alert_id},
        )
    ).all()


async def list_rules(db: Executor) -> Sequence[Row[Any]]:
    return (await db.execute(text(f"SELECT {_RULE_COLUMNS} FROM alert_rules ORDER BY id"))).all()


async def get_rule(db: Executor, rule_id: str) -> Row[Any] | None:
    return (
        await db.execute(text(f"SELECT {_RULE_COLUMNS} FROM alert_rules WHERE id = :id"), {"id": rule_id})
    ).first()


async def update_rule(
    db: Executor, rule_id: str, *, enabled: bool, severity: str, params_json: str
) -> Row[Any]:
    return (
        await db.execute(
            text(
                "UPDATE alert_rules SET enabled = :en, severity = :sev, params = CAST(:p AS jsonb) "
                f"WHERE id = :id RETURNING {_RULE_COLUMNS}"
            ),
            {"id": rule_id, "en": enabled, "sev": severity, "p": params_json},
        )
    ).one()
