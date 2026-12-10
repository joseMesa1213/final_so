"""Images: upload from the nodes (idempotent by image id) and the gallery the dashboard shows."""

import asyncio
import hashlib
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy import Row

from smarthive.contracts.image import ImageMeta
from smarthive.db.executor import Executor
from smarthive.media.storage import FORMATS, media_type, store
from smarthive.media.thumbnails import WIDTHS, thumbnail
from smarthive.repositories import images as repo
from smarthive.repositories import nodes as nodes_repo
from smarthive.schemas.images import Image
from smarthive.security import hash_refresh_token
from smarthive.services import Caller, Page, is_admin, paginate
from smarthive.services.errors import Conflict, Forbidden, Invalid, NotFound, TooLarge, UnsupportedMedia

# data-model retention: threat and varroa pictures are evidence, the rest is routine
_KEEP = {"threat": timedelta(days=365), "varroa": timedelta(days=365)}
_KEEP_DEFAULT = timedelta(days=30)


@dataclass(frozen=True)
class Upload:
    image_id: UUID
    created: bool  # False: the same image was already there (a retry), nothing was written


@dataclass(frozen=True)
class StoredFile:
    path: Path
    media_type: str


async def device_node(db: Executor, token: str) -> str | None:
    """The node a device token belongs to; None when no node has it."""
    return await nodes_repo.id_by_token_hash(db, hash_refresh_token(token))


async def upload(
    db: Executor, root: Path, node: str, meta: str, content_type: str | None, data: bytes, max_bytes: int
) -> Upload:
    """Check the image against its metadata and store it once. `data` may hold up to `max_bytes + 1` bytes,
    so that an image over the limit is told apart from one exactly at it."""
    try:
        m = ImageMeta.model_validate_json(meta)
    except ValidationError as e:
        raise Invalid(
            "Invalid meta", "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors()[:5])
        ) from None
    if m.node_id != node:
        raise Forbidden("The token belongs to another node")
    if content_type not in FORMATS:
        raise UnsupportedMedia("Only image/jpeg and image/png are accepted")
    magic, ext = FORMATS[content_type]
    if len(data) > max_bytes:
        raise TooLarge("Image too large")
    if not data.startswith(magic):
        raise UnsupportedMedia(f"The file is not a {ext.upper()}")
    if hashlib.sha256(data).hexdigest() != m.sha256:
        raise Invalid("sha256 does not match the file")

    known = await repo.sha256_of(db, m.image_id)
    if known is not None:
        if known != m.sha256:
            raise Conflict("image_id exists with a different hash")
        return Upload(m.image_id, created=False)

    rel = await asyncio.to_thread(store, root, m.sha256, data, ext)
    await repo.insert(
        db,
        {
            "id": m.image_id,
            "node_id": node,
            "captured_at": m.captured_at,
            "clock_synced": m.clock_synced,
            "reason": m.reason,
            "path": rel,
            "sha256": m.sha256,
            "bytes": len(data),
            "width": m.width,
            "height": m.height,
            "objects": "[" + ",".join(o.model_dump_json() for o in m.objects) + "]",
            "expires_at": m.captured_at + _KEEP.get(m.reason, _KEEP_DEFAULT),
        },
    )
    return Upload(m.image_id, created=True)


async def gallery(
    db: Executor,
    hive_id: UUID,
    *,
    reason: str | None,
    start: datetime | None,
    end: datetime | None,
    after: tuple[datetime, UUID] | None,
    limit: int,
) -> Page[Image]:
    rows = await repo.gallery(db, hive_id, reason=reason, start=start, end=end, after=after, limit=limit + 1)
    return paginate([Image(**r._mapping) for r in rows], limit)


async def latest(db: Executor, hive_id: UUID) -> Image:
    page = await gallery(db, hive_id, reason=None, start=None, end=None, after=None, limit=1)
    if not page.items:
        raise NotFound("No images yet")
    return page.items[0]


async def _visible(db: Executor, caller: Caller, image_id: UUID) -> Row[Any]:
    """Not found for someone else's image, and for an unassigned one unless the caller is an admin."""
    row = await repo.with_owner(db, image_id)
    if row is None or not (is_admin(caller) or row.owner_id == caller.id):
        raise NotFound("Image not found")
    return row


async def get(db: Executor, caller: Caller, image_id: UUID) -> Image:
    return Image(**(await _visible(db, caller, image_id))._mapping)


async def file(db: Executor, caller: Caller, image_id: UUID, root: Path, width: int | None) -> StoredFile:
    """The stored original, or its `width`-wide JPEG copy (made on first use)."""
    if width is not None and width not in WIDTHS:
        raise Invalid("Unsupported width", f"w must be one of {', '.join(map(str, WIDTHS))}")
    row = await _visible(db, caller, image_id)
    path = root / row.path
    if not path.is_file():
        raise NotFound("The file is gone")  # purged, or the volume was not restored
    if width is None:
        return StoredFile(path, media_type(path))
    try:
        return StoredFile(await asyncio.to_thread(thumbnail, root, row.path, width), "image/jpeg")
    except OSError:
        raise Invalid("The stored file cannot be resized") from None
