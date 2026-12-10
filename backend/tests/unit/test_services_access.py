"""Who sees what: the services ask the repositories with the caller's role and id, and hide the rest."""

from uuid import uuid4

import pytest

from smarthive.services import access
from smarthive.services.errors import NotFound
from tests.unit.fakes import FakeDb, Who


async def test_a_beekeeper_is_asked_about_as_an_owner() -> None:
    me, hive = uuid4(), uuid4()
    db = FakeDb().on("FROM hives h", {"id": hive})
    assert await access.hive(db, Who(me), hive) == hive
    (call,) = db.calls
    assert call.params == {"id": hive, "admin": False, "me": me}


async def test_an_admin_is_asked_about_as_an_admin() -> None:
    db = FakeDb().on("FROM apiaries", {"id": "x"})
    await access.apiary(db, Who(uuid4(), "admin"), uuid4())
    assert db.calls[0].params["admin"] is True


@pytest.mark.parametrize("kind,title", [("hive", "Hive not found"), ("apiary", "Apiary not found")])
async def test_what_the_caller_may_not_see_is_not_found(kind: str, title: str) -> None:
    with pytest.raises(NotFound) as e:
        await getattr(access, kind)(FakeDb(), Who(uuid4()), uuid4())
    assert e.value.title == title


async def test_only_the_visible_hives_of_a_subscription_are_kept() -> None:
    mine, other = uuid4(), uuid4()
    db = FakeDb().on("ANY(CAST(:ids AS uuid[]))", {"id": mine})
    assert await access.hives(db, Who(uuid4()), [mine, other]) == [mine]
    assert db.calls[0].params["ids"] == [str(mine), str(other)]
