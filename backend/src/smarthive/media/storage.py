"""The image volume: originals stored once under a path derived from their content."""

import os
from pathlib import Path

# accepted types: the first bytes that prove it, and the stored file's extension
FORMATS = {"image/jpeg": (b"\xff\xd8\xff", "jpg"), "image/png": (b"\x89PNG\r\n\x1a\n", "png")}
MEDIA_TYPES = {ext: media for media, (_magic, ext) in FORMATS.items()}


def store(root: Path, digest: str, data: bytes, ext: str) -> str:
    """Write once under a content-addressed path; returns the path relative to the image volume.

    The bytes go to a temporary file first and are renamed into place, so a reader never sees half a file.
    """
    rel = f"{digest[:2]}/{digest[2:4]}/{digest}.{ext}"
    target = root / rel
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_bytes(data)
        os.replace(tmp, target)
    return rel


def media_type(path: Path) -> str:
    return MEDIA_TYPES.get(path.suffix.lstrip("."), "image/jpeg")
