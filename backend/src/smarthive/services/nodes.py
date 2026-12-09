"""Node registry: an admin adds nodes and decides which hive each one is attached to.

A node gets its image-upload token by itself over MQTT (smarthive/ingest/device_token.py), so registering
it is all an admin does. Issuing a token here is for testing the upload by hand.
"""

import secrets

from smarthive.api.security import hash_refresh_token
from smarthive.db.executor import Executor
from smarthive.repositories import hives as hive_repo
from smarthive.repositories import nodes as repo
from smarthive.schemas.nodes import Assignment, IssuedToken, Node
from smarthive.services.errors import Conflict, NotFound


async def get(db: Executor, node_id: str) -> Node:
    row = await repo.get(db, node_id)
    if row is None:
        raise NotFound("Node not found")
    return Node(**row._mapping)


async def list_all(db: Executor) -> list[Node]:
    return [Node(**r._mapping) for r in await repo.list_all(db)]


async def register(db: Executor, node_id: str) -> Node:
    """A node that already talked over MQTT exists, and registering it again just returns it.
    Ids starting with `sim-` are simulators, whose data must never pass for a real colony."""
    await repo.insert_if_absent(db, node_id, simulated=node_id.startswith("sim-"))
    return await get(db, node_id)


async def issue_device_token(db: Executor, node_id: str) -> IssuedToken:
    """A new random token replaces the old one; only its hash is stored, so it is shown this once."""
    await get(db, node_id)
    token = secrets.token_urlsafe(32)
    await repo.set_token_hash(db, node_id, hash_refresh_token(token))
    return IssuedToken(node_id=node_id, device_token=token)


async def assign(db: Executor, node_id: str, assignment: Assignment) -> Node:
    await get(db, node_id)
    if not await hive_repo.exists(db, assignment.hive_id):
        raise NotFound("Hive not found")
    if not await repo.open_assignment(db, node_id, assignment.hive_id, assignment.valid_from):
        raise Conflict("Node is already assigned to a hive in that period; unassign it first")
    # Rows stored while the node had no hive stay unattributed until now.
    await repo.attribute_orphan_rows(db, node_id, assignment.hive_id, assignment.valid_from)
    return await get(db, node_id)


async def unassign(db: Executor, node_id: str) -> Node:
    await get(db, node_id)
    if not await repo.close_assignment(db, node_id):
        raise Conflict("Node is not assigned to a hive")
    return await get(db, node_id)
