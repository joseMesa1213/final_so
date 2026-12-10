"""Time windows, the cap on series points, and the user's own settings and inbox."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from smarthive.services import me, readings, window
from smarthive.services.errors import Invalid, NotFound
from smarthive.services.users import User
from tests.unit.fakes import FakeDb

USER = User(uuid4(), "a@b.c", "Ana", "beekeeper", True, None)


def test_a_window_defaults_to_the_last_days() -> None:
    end = datetime(2026, 5, 2, tzinfo=UTC)
    assert window(None, end, days=1) == (end - timedelta(days=1), end)


@pytest.mark.parametrize(
    "start,end,title",
    [
        (datetime(2026, 5, 1), datetime(2026, 5, 2, tzinfo=UTC), "start and end need a timezone offset"),
        (datetime(2026, 5, 2, tzinfo=UTC), datetime(2026, 5, 2, tzinfo=UTC), "start must be before end"),
    ],
)
def test_a_bad_window_is_invalid(start: datetime, end: datetime, title: str) -> None:
    with pytest.raises(Invalid) as e:
        window(start, end, days=1)
    assert e.value.title == title


async def test_a_series_over_the_cap_is_flagged_truncated(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(readings, "MAX_POINTS", 2)
    now = datetime.now(UTC)
    db = FakeDb().on("FROM readings", *({"ts": now, "value": float(i)} for i in range(3)))
    series = await readings.series(db, uuid4(), "temp_c", None, None, "raw")
    assert series.truncated and [p.value for p in series.points] == [0.0, 1.0]
    assert db.calls[0].params["n"] == 3  # one extra row says that more exist


async def test_an_empty_ntfy_topic_turns_ntfy_off() -> None:
    db = FakeDb().on("SELECT display_name", {"display_name": "Ana", "notify_email": True, "ntfy_topic": None})
    profile = await me.update(db, USER, {"ntfy_topic": ""})
    (update,) = db.ran("UPDATE users")
    assert update.params["ntfy_topic"] is None and profile.ntfy_topic is None


@pytest.mark.parametrize("field", ["display_name", "notify_email"])
async def test_name_and_email_flag_cannot_be_null(field: str) -> None:
    db = FakeDb()
    with pytest.raises(Invalid, match=f"{field} cannot be null"):
        await me.update(db, USER, {field: None})
    assert not db.calls


async def test_reading_someone_elses_notification_is_not_found() -> None:
    db = FakeDb().on("UPDATE notifications", rowcount=0)
    with pytest.raises(NotFound, match="Notification not found"):
        await me.read_one(db, USER.id, 7)
    assert db.calls[0].params == {"id": 7, "me": USER.id}
