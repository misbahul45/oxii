import asyncio
import base64
import hashlib
import hmac
from datetime import timedelta
from typing import Any
from uuid import UUID, uuid4

from pydantic import ConfigDict, Field
from sqlalchemy import select

from oxii.core.config import get_settings
from oxii.core.errors import ForbiddenError
from oxii.core.security import Identity, verify_password
from oxii.modules.accounts.models import User
from oxii.modules.auth.models import AuthToken
from oxii.modules.auth.repository import get_live_session, revoke_open_tokens
from oxii.modules.auth.tokens import hash_token
from oxii.modules.workspace.operations import Command, Context, Data

REAUTH_PURPOSE = "reauth"
REAUTH_TTL_SECONDS = 600
REAUTH_DERIVATION_CONTEXT = "oxii.approvals.reauth.v1"
REAUTH_SEPARATOR = "\x1f"


def derive_reauth_token(actor: Identity, token_id: UUID) -> str:
    if actor.session_id is None:
        raise ForbiddenError()
    secret = get_settings().session_secret_value
    message = REAUTH_SEPARATOR.join(
        (REAUTH_DERIVATION_CONTEXT, REAUTH_PURPOSE, str(actor.session_id), str(token_id))
    )
    digest = hmac.new(secret.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def verify_reauth_password(user: User, password: str) -> bool:
    if user.status != "active" or user.tenant_id is None:
        return False
    return verify_password(password, user.password_hash)


class Reauthenticate(Command):
    model_config = ConfigDict(str_strip_whitespace=False)
    password: str = Field(min_length=1, max_length=256, repr=False)

    def receipt_digest(self, actor: Identity) -> str:
        value = f"reauth:{actor.session_id}:{self.model_dump_json()}".encode()
        return hmac.new(
            get_settings().session_secret_value.encode(), value, hashlib.sha256
        ).hexdigest()

    def response_data(self, ctx: Context, result: Data) -> Data:
        token = derive_reauth_token(ctx.actor, UUID(result["reauth_token_id"]))
        return {**result, "reauth_token": token}

    async def apply(self, ctx: Context) -> Data:
        if ctx.actor.session_id is None:
            raise ForbiddenError("A live session is required for reauthentication")
        session = await get_live_session(ctx.db, ctx.actor.session_id)
        if session is None or session.user_id != ctx.actor.user_id:
            raise ForbiddenError("A live session is required for reauthentication")
        user = await ctx.db.scalar(
            select(User).where(User.id == ctx.actor.user_id).with_for_update()
        )
        if user is None or not await asyncio.to_thread(verify_reauth_password, user, self.password):
            raise ForbiddenError("Reauthentication failed")
        token_id = uuid4()
        raw = derive_reauth_token(ctx.actor, token_id)
        await revoke_open_tokens(
            ctx.db,
            user_id=ctx.actor.user_id,
            purpose=REAUTH_PURPOSE,
            revoked_at=ctx.now,
        )
        ctx.db.add(
            AuthToken(
                id=token_id,
                tenant_id=ctx.actor.tenant_id,
                user_id=ctx.actor.user_id,
                purpose=REAUTH_PURPOSE,
                token_hash=hash_token(raw),
                expires_at=ctx.now + timedelta(seconds=REAUTH_TTL_SECONDS),
            )
        )
        await ctx.db.flush()
        return {
            "reauth_token_id": str(token_id),
            "purpose": REAUTH_PURPOSE,
            "expires_at": (ctx.now + timedelta(seconds=REAUTH_TTL_SECONDS)).isoformat(),
        }


async def consume_reauth_token(ctx: Context, raw_token: str) -> dict[str, Any]:
    token_hash = hash_token(raw_token)
    token = await ctx.db.scalar(
        select(AuthToken)
        .where(AuthToken.token_hash == token_hash, AuthToken.purpose == REAUTH_PURPOSE)
        .with_for_update()
    )
    if (
        token is None
        or token.tenant_id != ctx.actor.tenant_id
        or token.user_id != ctx.actor.user_id
        or not hmac.compare_digest(
            derive_reauth_token(ctx.actor, token.id).encode(), raw_token.encode()
        )
        or token.consumed_at is not None
        or token.revoked_at is not None
        or token.expires_at <= ctx.now
    ):
        raise ForbiddenError("A fresh reauthentication is required")
    token.consumed_at = ctx.now
    await ctx.db.flush()
    return {
        "reauth_token_id": str(token.id),
        "reauthenticated": True,
        "reauthenticated_at": ctx.now.isoformat(),
    }
