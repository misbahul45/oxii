from fastapi import APIRouter, Request
from pydantic import BaseModel

from oxii.api.middleware import get_request_id

router = APIRouter(tags=["public-discovery"])


class HelpLinks(BaseModel):
    guide: str
    privacy: str


class PublicHelp(BaseModel):
    data: HelpLinks
    request_id: str


@router.get("/help")
async def public_help(request: Request) -> PublicHelp:
    return PublicHelp(
        data=HelpLinks(guide="/help", privacy="/help#privacy"),
        request_id=get_request_id(request.scope),
    )
