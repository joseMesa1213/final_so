"""Streamed queries: a connection of their own and a server-side cursor, read chunk by chunk."""

from collections.abc import AsyncIterator, Sequence
from typing import Any

from sqlalchemy import Row
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.sql.elements import TextClause


class EngineStreamer:
    """Satisfies `smarthive.db.executor.Streamer`. The connection is taken when the first chunk is asked
    for and given back when the last one has been read (or the reader stops)."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def chunks(
        self, statement: TextClause, params: dict[str, Any], size: int
    ) -> AsyncIterator[Sequence[Row[Any]]]:
        async with self._engine.connect() as conn:
            result = await conn.stream(statement, params)
            async for chunk in result.partitions(size):
                yield chunk
