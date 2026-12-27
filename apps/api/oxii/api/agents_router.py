"""Agents API router for the OXII backend.

Handles agent registry and execution endpoints.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request

from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity
from oxii.core.errors import AppError, ErrorCode
from oxii.core.security import Identity
from oxii.modules.agents.registry import list_agents as registered_agents

router = APIRouter(tags=["agents"])


@router.get(
    "",
    summary="List available agents",
)
async def list_agents(
    request: Request,
    identity: Identity = Depends(get_identity),
) -> dict[str, Any]:
    """List available agents for the authenticated user."""
    return {
        "data": {
            "items": [
                {
                    "id": agent.id,
                    "name": agent.name,
                    "description": agent.description,
                    "enabled": agent.status == "operational",
                }
                for agent in registered_agents()
            ]
        },
        "request_id": get_request_id(request.scope),
    }


@router.post(
    "/run",
    summary="Run an agent",
)
async def run_agent(
    identity: Identity = Depends(get_identity),
) -> dict[str, str]:
    """Run an agent execution thread."""
    raise AppError(ErrorCode.METHOD_NOT_ALLOWED, "Submit an agent task as a job", 405)
