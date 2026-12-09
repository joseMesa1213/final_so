"""HTTP for the node registry (administrators only). Rules in `smarthive.services.nodes`.

`POST /nodes/{id}/device-token` is there for testing the image upload by hand.
"""

from fastapi import APIRouter

from smarthive.api.deps import Admin, Conn
from smarthive.schemas.nodes import Assignment, IssuedToken, Node, NodeIn
from smarthive.services import nodes as service

router = APIRouter(tags=["nodes"])


@router.get("/api/v1/nodes", response_model=list[Node], summary="All nodes")
async def list_nodes(conn: Conn, _: Admin) -> list[Node]:
    return await service.list_all(conn)


@router.post("/api/v1/nodes", response_model=Node, status_code=201, summary="Register a node")
async def register_node(body: NodeIn, conn: Conn, _: Admin) -> Node:
    """Adds the node; a node that already talked over MQTT exists, and the call just returns it.

    The node asks for its device token over MQTT the first time it needs one; nothing to copy.
    """
    return await service.register(conn, body.id)


@router.post(
    "/api/v1/nodes/{node_id}/device-token",
    response_model=IssuedToken,
    summary="Issue a new device token by hand (testing)",
)
async def issue_device_token(node_id: str, conn: Conn, _: Admin) -> IssuedToken:
    """Replaces the node's token, for uploading images from Postman. The real node gets its own over MQTT,
    and asks again (replacing this one) when the API refuses its old one."""
    return await service.issue_device_token(conn, node_id)


@router.get("/api/v1/nodes/{node_id}", response_model=Node, summary="One node")
async def get_node(node_id: str, conn: Conn, _: Admin) -> Node:
    return await service.get(conn, node_id)


@router.post("/api/v1/nodes/{node_id}/assign", response_model=Node, summary="Attach a node to a hive")
async def assign_node(node_id: str, body: Assignment, conn: Conn, _: Admin) -> Node:
    return await service.assign(conn, node_id, body)


@router.post("/api/v1/nodes/{node_id}/unassign", response_model=Node, summary="Detach a node from its hive")
async def unassign_node(node_id: str, conn: Conn, _: Admin) -> Node:
    return await service.unassign(conn, node_id)
