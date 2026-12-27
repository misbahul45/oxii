"""Agents API router for the OXII backend.

Handles agent registry and execution endpoints.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from oxii.core.dependencies import get_identity
from oxii.core.security import Identity

router = APIRouter(tags=["agents"])


@router.get(
    "/",
    summary="List available agents",
)
async def list_agents(
    identity: Identity = Depends(get_identity),
) -> dict[str, list[str]]:
    """List available agents for the authenticated user."""
    from oxii.modules.agents.registry import get_available_agents

    agents = get_available_agents()
    return {"agents": agents}


@router.post(
    "/run",
    summary="Run an agent",
)
async def run_agent(
    identity: Identity = Depends(get_identity),
) -> dict[str, str]:
    """Run an agent execution thread."""
    return {"job_id": "pending"}