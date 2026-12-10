"""Image upload: the checks before anything is written, and that a retried upload stores nothing twice."""

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest

from smarthive.services import images
from smarthive.services.errors import Conflict, Forbidden, Invalid, TooLarge, UnsupportedMedia
from tests.unit.fakes import FakeDb

JPEG = b"\xff\xd8\xff" + b"x" * 100
CAPTURED = datetime(2026, 5, 1, 12, tzinfo=UTC)


def _meta(
    data: bytes = JPEG, *, image_id: UUID | None = None, node: str = "n1", reason: str = "threat"
) -> str:
    return json.dumps(
        {
            "image_id": str(image_id or uuid4()),
            "node_id": node,
            "captured_at": CAPTURED.isoformat(),
            "clock_synced": True,
            "reason": reason,
            "sha256": hashlib.sha256(data).hexdigest(),
        }
    )


async def _upload(db: FakeDb, root: Path, meta: str, data: bytes = JPEG, **kw: Any) -> images.Upload:
    args: dict[str, Any] = {"content_type": "image/jpeg", "max_bytes": 1000} | kw
    return await images.upload(db, root, "n1", meta, args["content_type"], data, args["max_bytes"])


async def test_a_new_image_is_stored_once_with_its_retention(tmp_path: Path) -> None:
    db = FakeDb()
    done = await _upload(db, tmp_path, _meta(reason="threat"))
    assert done.created
    (insert,) = db.ran("INSERT INTO images")
    assert insert.params["expires_at"] == CAPTURED + timedelta(days=365)  # evidence is kept a year
    assert (tmp_path / insert.params["path"]).read_bytes() == JPEG


async def test_routine_images_are_kept_a_month(tmp_path: Path) -> None:
    db = FakeDb()
    await _upload(db, tmp_path, _meta(reason="periodic"))
    assert db.ran("INSERT INTO images")[0].params["expires_at"] == CAPTURED + timedelta(days=30)


async def test_a_retried_upload_writes_nothing(tmp_path: Path) -> None:
    image_id = uuid4()
    db = FakeDb().on("SELECT sha256 FROM images", {"sha256": hashlib.sha256(JPEG).hexdigest()})
    done = await _upload(db, tmp_path, _meta(image_id=image_id))
    assert (done.image_id, done.created) == (image_id, False)
    assert not db.ran("INSERT") and not any(tmp_path.iterdir())


async def test_the_same_id_with_other_bytes_is_a_conflict(tmp_path: Path) -> None:
    db = FakeDb().on("SELECT sha256 FROM images", {"sha256": "0" * 64})
    with pytest.raises(Conflict):
        await _upload(db, tmp_path, _meta())
    assert not any(tmp_path.iterdir())


@pytest.mark.parametrize(
    "meta,data,kw,error",
    [
        ("{", JPEG, {}, Invalid),
        (_meta(node="n2"), JPEG, {}, Forbidden),
        (_meta(), JPEG, {"content_type": "image/gif"}, UnsupportedMedia),
        (_meta(), JPEG, {"max_bytes": 10}, TooLarge),
        (_meta(b"GIF89a"), b"GIF89a", {}, UnsupportedMedia),
        (_meta(b"other"), JPEG, {}, Invalid),
    ],
    ids=["bad meta", "other node", "type", "size", "magic bytes", "sha256"],
)
async def test_a_refused_upload_touches_neither_disk_nor_database(
    tmp_path: Path, meta: str, data: bytes, kw: dict[str, Any], error: type[Exception]
) -> None:
    db = FakeDb()
    with pytest.raises(error):
        await _upload(db, tmp_path, meta, data, **kw)
    assert not db.calls and not any(tmp_path.iterdir())
