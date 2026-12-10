"""Acknowledging and resolving: the service checks visibility first and turns a refused move into 409.

Which state allows which move is decided by the UPDATE's WHERE clause; the integration tests cover it.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import pytest

from smarthive.services import alerts
from smarthive.services.errors import Conflict, Invalid, NotFound
from tests.unit.fakes import FakeDb, Who


def _alert(alert_id: UUID, state: str) -> dict[str, Any]:
    now = datetime.now(UTC)
    return {
        "id": alert_id, "hive_id": uuid4(), "node_id": "n1", "rule_id": "temperature_out_of_range",
        "severity": "warning", "state": state, "title": "Hot", "details": {}, "opened_at": now,
        "last_seen_at": now, "acknowledged_at": None, "acknowledged_by": None, "resolved_at": None,
        "resolved_by": None, "resolution_note": None,
    }  # fmt: skip


async def test_an_invisible_alert_is_not_found_and_nothing_changes() -> None:
    db = FakeDb()
    with pytest.raises(NotFound):
        await alerts.move(db, Who(uuid4()), uuid4(), "acknowledged", None)
    assert not db.ran("UPDATE")


async def test_a_move_the_state_does_not_allow_is_a_conflict() -> None:
    alert_id = uuid4()
    db = FakeDb().on("FROM alerts", _alert(alert_id, "resolved"))  # the UPDATE ... RETURNING finds no row
    db.answers.insert(0, ("UPDATE alerts", [], None))
    with pytest.raises(Conflict, match="acknowledged"):
        await alerts.move(db, Who(uuid4()), alert_id, "acknowledged", None)
    assert not db.ran("INSERT INTO alert_events")


async def test_a_move_is_logged_with_its_actor_and_note() -> None:
    alert_id, me = uuid4(), uuid4()
    db = FakeDb().on("UPDATE alerts", {"id": alert_id}).on("FROM alerts", _alert(alert_id, "resolved"))
    moved = await alerts.move(db, Who(me), alert_id, "resolved", "queen replaced")
    assert moved.state == "resolved"
    (log,) = db.ran("INSERT INTO alert_events")
    assert (log.params["k"], log.params["u"], log.params["d"]) == (
        "resolved",
        me,
        '{"note": "queen replaced"}',
    )
    assert db.ran("pg_notify")  # the live feed hears about it


async def test_a_rule_keeps_the_types_of_its_parameters() -> None:
    db = FakeDb().on("FROM alert_rules", {"params": {"max_c": 38.0, "minutes": 60}})
    with pytest.raises(Invalid, match="Unknown parameter"):
        await alerts.update_rule(db, "r", {"params": {"max_cc": 40}})
    with pytest.raises(Invalid, match="minutes must be int"):
        await alerts.update_rule(db, "r", {"params": {"minutes": "60"}})
    with pytest.raises(Invalid, match="cannot be null"):
        await alerts.update_rule(db, "r", {"enabled": None})
    assert not db.ran("UPDATE")
