"""Alerts as people handle them: who sees which alert, acknowledging and resolving, and rule thresholds."""

import json
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from smarthive.alerts import store
from smarthive.db.executor import Executor
from smarthive.repositories import alerts as repo
from smarthive.schemas.alerts import Alert, AlertDetail, AlertEvent, AlertRule
from smarthive.services import Caller, Page, is_admin, paginate
from smarthive.services.errors import Conflict, Invalid, NotFound


async def list_visible(
    db: Executor,
    caller: Caller,
    *,
    state: str | None,
    severity: str | None,
    hive_id: UUID | None,
    after: tuple[datetime, UUID] | None,
    limit: int,
) -> Page[Alert]:
    """Beekeepers see alerts of their own hives; administrators also see those with no hive."""
    after_ts, after_id = after or (None, None)
    rows = await repo.list_visible(
        db,
        admin=is_admin(caller),
        owner_id=caller.id,
        state=state,
        severity=severity,
        hive_id=hive_id,
        after_ts=after_ts,
        after_id=after_id,
        limit=limit + 1,
    )
    return paginate([Alert(**r._mapping) for r in rows], limit)


async def get(db: Executor, caller: Caller, alert_id: UUID) -> Alert:
    """404 for an alert the caller may not see, the same as for one that does not exist."""
    row = await repo.get_visible(db, alert_id, admin=is_admin(caller), owner_id=caller.id)
    if row is None:
        raise NotFound("Alert not found")
    return Alert(**row._mapping)


async def detail(db: Executor, caller: Caller, alert_id: UUID) -> AlertDetail:
    alert = await get(db, caller, alert_id)
    events = await repo.events(db, alert_id)
    return AlertDetail(**alert.model_dump(), events=[AlertEvent(**e._mapping) for e in events])


async def move(db: Executor, caller: Caller, alert_id: UUID, to: str, note: str | None) -> Alert:
    """acknowledged: from open. resolved: from open or acknowledged."""
    await get(db, caller, alert_id)
    if not await store.transition(db, alert_id, to, caller.id, note, datetime.now(UTC)):
        raise Conflict(f"Alert cannot move to {to} from its current state")
    return await get(db, caller, alert_id)


async def list_rules(db: Executor) -> list[AlertRule]:
    return [AlertRule(**r._mapping) for r in await repo.list_rules(db)]


async def update_rule(db: Executor, rule_id: str, changes: dict[str, Any]) -> AlertRule:
    """Only the fields present change. Parameters keep their keys and types: a new key would be ignored by
    the rule, so it is a typo."""
    row = await repo.get_rule(db, rule_id)
    if row is None:
        raise NotFound("Rule not found")
    if (
        changes.get("enabled", False) is None
        or changes.get("severity", "info") is None
        or changes.get("params", {}) is None
    ):
        raise Invalid("enabled, severity and params cannot be null")
    params = row.params
    if "params" in changes:
        unknown = set(changes["params"]) - set(params)
        if unknown:
            raise Invalid("Unknown parameter", ", ".join(sorted(unknown)))
        for k, v in changes["params"].items():
            if type(v) is not type(params[k]) and not (
                isinstance(v, int | float) and isinstance(params[k], int | float)
            ):
                raise Invalid(f"Parameter {k} must be {type(params[k]).__name__}")
        params = {**params, **changes["params"]}
    updated = await repo.update_rule(
        db,
        rule_id,
        enabled=changes.get("enabled", row.enabled),
        severity=changes.get("severity", row.severity),
        params_json=json.dumps(params),
    )
    return AlertRule(**updated._mapping)
