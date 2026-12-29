from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.api.middleware import get_request_id
from oxii.core.dependencies import get_identity, get_session_factory
from oxii.core.security import Identity
from oxii.modules.auth.session_listing.schemas import SessionListData, SessionListResponse
from oxii.modules.auth.session_listing.service import SessionListingService

router = APIRouter(tags=["auth"])

SessionFactory = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]


def get_session_listing_service(
    session_factory: SessionFactory,
) -> SessionListingService:
    return SessionListingService(session_factory=session_factory)


@router.get(
    "/sessions",
    response_model=SessionListResponse,
    summary="List the caller's active sessions",
    description="List the caller's sessions that are unexpired and not revoked.",
    responses={401: {"description": "Missing, expired or revoked session"}},
)
async def list_sessions(
    *,
    request: Request,
    response: Response,
    identity: Annotated[Identity, Depends(get_identity)],
    service: Annotated[SessionListingService, Depends(get_session_listing_service)],
) -> SessionListResponse:
    sessions = await service.list_sessions(identity=identity)
    response.headers["Cache-Control"] = "no-store"
    return SessionListResponse(
        data=SessionListData(sessions=sessions),
        request_id=get_request_id(request.scope),
    )
