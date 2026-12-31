import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import insert
from sqlalchemy.exc import DBAPIError

from oxii.core.security import hash_password
from oxii.modules.accounts.models import Tenant, User
from oxii.modules.billing import repository, service
from oxii.modules.billing.seed import seed_plans
from tests.integration.test_auth_lifecycle import (
    PASSWORD,
    AuthEnv,
    _bearer,
    _key,
    _register_verified,
    auth_env,
    login,
    sent_emails,
)

__all__ = ["auth_env", "sent_emails"]
pytestmark = pytest.mark.integration
path = "/api/v1/plans"


@pytest.fixture
def admin(auth_env: AuthEnv) -> dict[str, str]:
    tenant_id = uuid4()
    with auth_env.engine.begin() as db:
        db.execute(
            insert(Tenant).values(id=tenant_id, name="Platform", slug="oxii-platform-internal")
        )
        db.execute(
            insert(User).values(
                tenant_id=tenant_id,
                email="plans@example.test",
                role="ADMIN",
                email_verified_at=datetime.now(UTC),
                password_hash=hash_password(PASSWORD),
            )
        )
    asyncio.run(seed_plans(auth_env.session_factory))
    asyncio.run(seed_plans(auth_env.session_factory))
    return _bearer(login(auth_env.client, "plans@example.test").json()["data"]["token"])


def test_plans_authorization_and_replay(
    auth_env: AuthEnv, admin: dict[str, str], sent_emails: list[dict[str, str]]
) -> None:
    client = auth_env.client
    _, token, _ = _register_verified(auth_env, sent_emails)
    assert client.get(path).status_code == 401
    assert client.get(path, headers=_bearer(token)).status_code == 403
    listing = client.get(path, headers=admin)
    assert listing.headers["cache-control"] == "no-store"
    items = listing.json()["data"]["items"]
    assert len(items) == 4
    original = next(i["current"] for i in items if i["current"]["plan"]["code"] == "PROFESSIONAL")
    plan_id = original["plan"]["plan_id"]
    history = f"{path}/{plan_id}/versions"
    request = {
        "plan_id": plan_id,
        "expected_version": 1,
        "price": {"amount": "275000", "currency": "IDR"},
        "effective_at": None,
        "reason": "Review price",
        "confirm": True,
    }
    headers = {**admin, "Idempotency-Key": _key()}
    user = {**_bearer(token), "Idempotency-Key": _key()}
    assert client.get(history, headers=user).status_code == 403
    assert client.post(path, headers=user, json=request).status_code == 403

    def send(_: int) -> Any:
        return client.post(path, headers=headers, json=request)

    with ThreadPoolExecutor(2) as pool:
        first, replay = pool.map(send, range(2))
    assert first.status_code == replay.status_code == 200
    assert first.json()["data"] == replay.json()["data"]
    assert first.json()["request_id"] != replay.json()["request_id"]
    assert first.json()["data"]["version"] == 2
    conflict = client.post(path, headers=headers, json=dict(request, reason="Changed"))
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    assert client.get(history, headers=admin).json()["data"]["items"] == [
        first.json()["data"],
        original,
    ]
    assert client.get(history + "?before_version=2", headers=admin).json()["data"]["items"] == [
        original
    ]
    assert auth_env.scalar("SELECT role FROM users WHERE email='plans@example.test'") == "ADMIN"
    assert client.post("/api/v1/auth/logout", headers=admin).status_code == 200
    assert send(0).status_code == 401


def test_two_writers_one_schedule(auth_env: AuthEnv, admin: dict[str, str]) -> None:
    client = auth_env.client
    tenant_id = auth_env.scalar("SELECT tenant_id FROM users WHERE email='plans@example.test'")
    with auth_env.engine.begin() as db:
        db.execute(
            insert(User).values(
                tenant_id=tenant_id,
                email="other-admin@example.test",
                role="ADMIN",
                email_verified_at=datetime.now(UTC),
                password_hash=hash_password(PASSWORD),
            )
        )
    other = _bearer(login(client, "other-admin@example.test").json()["data"]["token"])
    current = client.get(path, headers=admin).json()["data"]["items"][1]["current"]
    plan_id = current["plan"]["plan_id"]
    effective = datetime.now(UTC) + timedelta(hours=1)
    body = {
        "plan_id": plan_id,
        "expected_version": 1,
        "price": {"amount": "300000", "currency": "IDR"},
        "effective_at": effective.isoformat().replace("+00:00", "Z"),
        "reason": "New period",
        "confirm": True,
    }

    def submit(actor: dict[str, str], version: int = 1) -> int:
        response = client.post(
            path,
            headers={**actor, "Idempotency-Key": _key()},
            json=dict(body, expected_version=version),
        )
        return response.status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(submit, [admin, other])) == [200, 409]
    assert submit(admin, 2) == 409
    result = client.get(path, headers=admin).json()["data"]["items"][1]
    assert result["current"] == current
    assert result["scheduled"]["version"] == 2


def test_retry_after_activation_and_immutable_audit(
    auth_env: AuthEnv, admin: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    client = auth_env.client
    current = client.get(path, headers=admin).json()["data"]["items"][2]["current"]
    plan = current["plan"]
    effective = datetime.now(UTC) + timedelta(days=1)
    change = {
        "plan_id": plan["plan_id"],
        "expected_version": 1,
        "effective_at": effective.isoformat().replace("+00:00", "Z"),
        "reason": "Suspend AI access",
        "confirm": True,
        "entitlement_changes": [dict(plan["entitlements"][0], enabled=False, quota_limit=None)],
    }
    headers = {**admin, "Idempotency-Key": _key()}
    saved = client.post(path, headers=headers, json=change)
    assert saved.status_code == 200
    assert saved.json()["data"]["plan"]["entitlements"][0]["enabled"] is False

    class AtActivation(datetime):
        @classmethod
        def now(cls, tz: Any = None) -> "AtActivation":
            return cls.fromtimestamp(effective.timestamp(), tz)

    monkeypatch.setattr(service, "datetime", AtActivation)
    assert client.get(path, headers=admin).json()["data"]["items"][2] == {
        "current": saved.json()["data"],
        "scheduled": None,
    }
    assert client.post(path, headers=headers, json=change).json()["data"] == saved.json()["data"]
    assert auth_env.scalar("SELECT count(*) FROM billing_plan_revisions WHERE version=2") == 1
    for sql in (
        "UPDATE billing_plan_revisions SET reason='other' WHERE version=2",
        "DELETE FROM billing_plan_revisions WHERE version=2",
    ):
        with pytest.raises(DBAPIError, match="append-only"):
            auth_env.execute(sql)


def test_plan_migration_round_trip(auth_env: AuthEnv) -> None:
    with auth_env.engine.begin() as db:
        config = Config("alembic.ini")
        config.attributes["connection"] = db
        command.downgrade(config, "f6a8d3e21b40")
        command.upgrade(config, "b7c31a9d524e")
    assert auth_env.scalar("SELECT count(*) FROM billing_plan_revisions") == 0


def test_revocation_while_waiting_for_a_plan_prevents_write(
    auth_env: AuthEnv, admin: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    latest = repository.latest

    async def revoke_before_lock(*args: Any) -> Any:
        auth_env.execute("UPDATE auth_sessions SET revoked_at = now()")
        return await latest(*args)

    monkeypatch.setattr(repository, "latest", revoke_before_lock)
    response = auth_env.client.post(
        path,
        headers={**admin, "Idempotency-Key": _key()},
        json={
            "plan_id": "30000000-0000-4000-8000-000000000003",
            "expected_version": 1,
            "effective_at": None,
            "price": {"amount": "275000", "currency": "IDR"},
            "reason": "Review price",
            "confirm": True,
        },
    )
    assert response.status_code == 401
    assert auth_env.scalar("SELECT count(*) FROM billing_plan_revisions") == 4
