"""HTTP for alerts and alert rules. Rules in `smarthive.services.alerts`, SQL in `smarthive.repositories`."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter

from smarthive.api.deps import Admin, Conn, CurrentUser
from smarthive.api.errors import Problem
from smarthive.api.pagination import Cursor, Limit, decode_cursor, encode_cursor
from smarthive.schemas.alerts import Alert, AlertDetail, AlertPage, AlertRule, AlertRulePatch, Resolution
from smarthive.services import alerts as service

router = APIRouter(prefix="/api/v1", tags=["alerts"])


def _decode_alert_cursor(cursor: str | None) -> tuple[datetime, UUID] | None:
    """The cursor is `<opened_at ISO 8601>|<alert id>` of the last alert of the previous page."""
    after = decode_cursor(cursor)
    try:
        return None if after is None else (datetime.fromisoformat(after[:-37]), UUID(after[-36:]))
    except ValueError:
        raise Problem(400, "Invalid cursor") from None


@router.get("/alerts", response_model=AlertPage, summary="Alerts the caller may see, newest first")
async def list_alerts(
    conn: Conn,
    user: CurrentUser,
    state: Literal["open", "acknowledged", "resolved"] | None = None,
    severity: Literal["info", "warning", "critical"] | None = None,
    hive_id: UUID | None = None,
    limit: Limit = 50,
    cursor: Cursor = None,
) -> AlertPage:
    page = await service.list_visible(
        conn,
        user,
        state=state,
        severity=severity,
        hive_id=hive_id,
        after=_decode_alert_cursor(cursor),
        limit=limit,
    )
    last = page.items[-1] if page.has_more else None
    return AlertPage(
        items=page.items,
        next_cursor=encode_cursor(f"{last.opened_at.isoformat()}|{last.id}") if last else None,
    )


@router.get("/alerts/{alert_id}", response_model=AlertDetail, summary="An alert with its event log")
async def get_alert(alert_id: UUID, conn: Conn, user: CurrentUser) -> AlertDetail:
    return await service.detail(conn, user, alert_id)


@router.post("/alerts/{alert_id}/acknowledge", response_model=Alert, summary="Mark as seen")
async def acknowledge(alert_id: UUID, conn: Conn, user: CurrentUser) -> Alert:
    return await service.move(conn, user, alert_id, "acknowledged", None)


@router.post("/alerts/{alert_id}/resolve", response_model=Alert, summary="Mark as handled")
async def resolve(alert_id: UUID, body: Resolution, conn: Conn, user: CurrentUser) -> Alert:
    return await service.move(conn, user, alert_id, "resolved", body.note)


@router.get("/alert-rules", response_model=list[AlertRule], summary="Predefined rules and thresholds")
async def list_rules(conn: Conn, _: CurrentUser) -> list[AlertRule]:
    return await service.list_rules(conn)


@router.patch("/alert-rules/{rule_id}", response_model=AlertRule, summary="Adjust a rule (administrator)")
async def patch_rule(rule_id: str, body: AlertRulePatch, conn: Conn, _: Admin) -> AlertRule:
    return await service.update_rule(conn, rule_id, body.model_dump(exclude_unset=True))
