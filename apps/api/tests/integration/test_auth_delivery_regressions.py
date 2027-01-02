from __future__ import annotations

import asyncio
import hashlib
import os
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from main import create_app
from oxii.core.config import get_settings
from oxii.core.dependencies import get_session_factory
from oxii.modules.auth.mail import AuthMailer
from oxii.modules.auth.registration import RegistrationOutcome, RegistrationService

pytestmark = pytest.mark.integration

PASSWORD = "correct horse battery staple"
NEW_PASSWORD = "staple battery horse correct"
OTHER_PASSWORD = "battery correct horse staple"
SCHEMA_PREFIX = "test_auth_delivery_"


@dataclass
class ResponseState:
    body_sent: bool = False


class ResponseOrderMiddleware:
    def __init__(self, app: Any, state: ResponseState) -> None:
        self.app = app
        self.state = state

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def record_send(message: dict[str, Any]) -> None:
            await send(message)
            if message["type"] == "http.response.body" and not message.get("more_body", False):
                self.state.body_sent = True

        await self.app(scope, receive, record_send)


@dataclass
class AuthEnv:
    client: TestClient
    engine: sa.Engine
    session_factory: async_sessionmaker[AsyncSession]
    response_state: ResponseState

    def rows(self, sql: str, **params: Any) -> list[dict[str, Any]]:
        with self.engine.connect() as connection:
            result = connection.execute(sa.text(sql), params)
            return [dict(row._mapping) for row in result]

    def scalar(self, sql: str, **params: Any) -> Any:
        with self.engine.connect() as connection:
            return connection.execute(sa.text(sql), params).scalar()

    def execute(self, sql: str, **params: Any) -> None:
        with self.engine.begin() as connection:
            connection.execute(sa.text(sql), params)


@pytest.fixture
def auth_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[AuthEnv]:
    monkeypatch.setattr(get_settings(), "auth_instant_activation", False)
    direct = sa.engine.make_url(os.environ["DATABASE_DIRECT_URL"])
    assert direct.host in {"postgres", "localhost", "127.0.0.1"}
    assert direct.database == "oxii"
    schema = f"{SCHEMA_PREFIX}{uuid4().hex}"

    admin = sa.create_engine(direct.set(drivername="postgresql+psycopg"))
    with admin.begin() as connection:
        connection.execute(sa.schema.CreateSchema(schema))
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
        config = Config("alembic.ini")
        config.attributes["connection"] = connection
        command.upgrade(config, "head")

    app_engine = create_async_engine(
        os.environ["DATABASE_URL"],
        poolclass=NullPool,
        connect_args={"server_settings": {"search_path": schema}},
    )
    session_factory = async_sessionmaker(app_engine, class_=AsyncSession, expire_on_commit=False)
    probe = sa.create_engine(
        direct.set(drivername="postgresql+psycopg"),
        connect_args={"options": f"-csearch_path={schema}"},
    )
    app = create_app()
    response_state = ResponseState()
    app.add_middleware(ResponseOrderMiddleware, state=response_state)
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            yield AuthEnv(
                client=client,
                engine=probe,
                session_factory=session_factory,
                response_state=response_state,
            )
    finally:
        probe.dispose()
        with admin.begin() as connection:
            connection.execute(sa.text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin.dispose()


@pytest.fixture
def sent_emails(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, str]]:
    calls: list[dict[str, str]] = []

    async def fake_send(*, recipient: str, purpose: str, token: str, delivery_id: str) -> None:
        calls.append(
            {
                "recipient": recipient,
                "purpose": purpose,
                "token": token,
                "delivery_id": delivery_id,
            }
        )

    monkeypatch.setattr("oxii.modules.auth.mail._send", fake_send)
    return calls


@pytest.fixture
def ordered_emails(auth_env: AuthEnv, monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []

    async def probing_send(*, recipient: str, purpose: str, token: str, delivery_id: str) -> None:
        calls.append(
            {
                "recipient": recipient,
                "purpose": purpose,
                "token": token,
                "delivery_id": delivery_id,
                "after_response": auth_env.response_state.body_sent,
            }
        )

    monkeypatch.setattr("oxii.modules.auth.mail._send", probing_send)
    return calls


def _email() -> str:
    return f"owner-{uuid4().hex}@example.test"


def _key() -> str:
    return f"key-{uuid4().hex}"


def register(
    client: TestClient, email: str, *, password: str = PASSWORD, key: str | None = None
) -> Any:
    return client.post(
        "/api/v1/authentication/requests",
        json={"email": email, "password": password},
        headers={"Idempotency-Key": key or _key()},
    )


def verify(client: TestClient, token: str, *, key: str | None = None) -> Any:
    return client.post(
        "/api/v1/auth/email/verify",
        json={"token": token},
        headers={"Idempotency-Key": key or _key()},
    )


def login(client: TestClient, email: str, *, password: str = PASSWORD) -> Any:
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def request_reset(client: TestClient, email: str, *, key: str | None = None) -> Any:
    return client.post(
        "/api/v1/auth/password/reset",
        json={"email": email},
        headers={"Idempotency-Key": key or _key()},
    )


def confirm_reset(
    client: TestClient, token: str, *, password: str = NEW_PASSWORD, key: str | None = None
) -> Any:
    return client.post(
        "/api/v1/auth/password/reset/confirm",
        json={"token": token, "password": password},
        headers={"Idempotency-Key": key or _key()},
    )


def _register_verified(env: AuthEnv, emails: list[dict[str, str]]) -> str:
    email = _email()
    assert register(env.client, email).status_code == 202
    assert verify(env.client, emails[-1]["token"]).status_code == 200
    return email


def _mailer(env: AuthEnv) -> AuthMailer:
    return AuthMailer(settings=get_settings(), session_factory=env.session_factory)


def _retry_due(env: AuthEnv, *, limit: int = 10) -> int:
    return asyncio.run(_mailer(env).retry_due(limit=limit))


def _make_due(env: AuthEnv) -> None:
    env.execute("UPDATE auth_email_deliveries SET next_attempt_at = now() - interval '1 minute'")


def _install_failing_send(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, str]]:
    attempts: list[dict[str, str]] = []

    async def failing_send(*, recipient: str, purpose: str, token: str, delivery_id: str) -> None:
        attempts.append(
            {
                "recipient": recipient,
                "purpose": purpose,
                "token": token,
                "delivery_id": delivery_id,
            }
        )
        raise RuntimeError("transport unavailable")

    monkeypatch.setattr("oxii.modules.auth.mail._send", failing_send)
    return attempts


def _install_working_send(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, str]]:
    attempts: list[dict[str, str]] = []

    async def working_send(*, recipient: str, purpose: str, token: str, delivery_id: str) -> None:
        attempts.append(
            {
                "recipient": recipient,
                "purpose": purpose,
                "token": token,
                "delivery_id": delivery_id,
            }
        )

    monkeypatch.setattr("oxii.modules.auth.mail._send", working_send)
    return attempts


def test_registration_answers_before_the_mail_transport_runs(
    auth_env: AuthEnv, ordered_emails: list[dict[str, Any]]
) -> None:
    response = register(auth_env.client, _email())

    assert response.status_code == 202
    assert response.json()["data"] == {"status": "pending_verification"}
    assert [(sent["purpose"], sent["after_response"]) for sent in ordered_emails] == [
        ("verify", True)
    ]
    assert auth_env.scalar("SELECT status FROM auth_email_deliveries") == "sent"


def test_reset_request_answers_before_the_mail_transport_runs(
    auth_env: AuthEnv, ordered_emails: list[dict[str, Any]]
) -> None:
    email = _email()
    assert register(auth_env.client, email).status_code == 202
    assert verify(auth_env.client, ordered_emails[-1]["token"]).status_code == 200

    response = request_reset(auth_env.client, email)

    assert response.status_code == 202
    assert response.json()["data"] == {"status": "reset_requested"}
    assert [(sent["purpose"], sent["after_response"]) for sent in ordered_emails] == [
        ("verify", True),
        ("reset", True),
    ]


def test_reset_request_for_unregistered_address_is_indistinguishable(
    auth_env: AuthEnv, ordered_emails: list[dict[str, Any]]
) -> None:
    known = _email()
    assert register(auth_env.client, known).status_code == 202
    assert verify(auth_env.client, ordered_emails[-1]["token"]).status_code == 200
    sent_before = len(ordered_emails)

    registered = request_reset(auth_env.client, known)
    unregistered = request_reset(auth_env.client, _email())

    assert registered.status_code == unregistered.status_code == 202
    assert registered.json()["data"] == unregistered.json()["data"] == {"status": "reset_requested"}
    assert len(ordered_emails) == sent_before + 1
    assert ordered_emails[-1]["after_response"] is True


def test_registration_of_active_address_stays_generic(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email = _email()
    assert register(auth_env.client, email).status_code == 202
    assert verify(auth_env.client, sent_emails[0]["token"]).status_code == 200
    sent_before = len(sent_emails)

    duplicate = register(auth_env.client, email)

    assert duplicate.status_code == 202
    assert duplicate.json()["data"] == {"status": "pending_verification"}
    assert len(sent_emails) == sent_before
    assert auth_env.scalar("SELECT count(*) FROM users") == 1
    assert auth_env.scalar("SELECT count(*) FROM tenants") == 1
    assert auth_env.scalar("SELECT count(*) FROM auth_tokens WHERE purpose = 'verify'") == 1
    assert auth_env.scalar("SELECT count(*) FROM auth_email_deliveries") == 1
    assert auth_env.scalar("SELECT count(*) FROM auth_sessions") == 0
    assert (
        auth_env.scalar(
            "SELECT count(*) FROM users WHERE email = :email AND status = 'active'", email=email
        )
        == 1
    )


def test_concurrent_registrations_of_one_address_create_one_account(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email = _email()

    async def run_pair() -> list[RegistrationOutcome]:
        services = [
            RegistrationService(settings=get_settings(), session_factory=auth_env.session_factory)
            for _ in range(2)
        ]
        outcomes = await asyncio.gather(
            *(
                service.request(
                    email=email,
                    password=PASSWORD,
                    idempotency_key=_key(),
                    client_ip="concurrent-registration",
                )
                for service in services
            ),
            return_exceptions=True,
        )
        return [outcome for outcome in outcomes if isinstance(outcome, RegistrationOutcome)]

    outcomes = asyncio.run(run_pair())
    deliveries = [outcome.delivery_id for outcome in outcomes if outcome.delivery_id is not None]

    assert [outcome.status for outcome in outcomes] == [
        "pending_verification",
        "pending_verification",
    ]
    assert len(deliveries) == 1
    assert asyncio.run(_mailer(auth_env).dispatch(deliveries[0])) is True
    assert auth_env.scalar("SELECT count(*) FROM users WHERE email = :email", email=email) == 1
    assert auth_env.scalar("SELECT count(*) FROM tenants") == 1
    assert auth_env.scalar("SELECT count(*) FROM auth_tokens") == 1
    assert auth_env.scalar("SELECT count(*) FROM auth_email_deliveries") == 1
    assert len(sent_emails) == 1


def test_registration_replay_is_answered_before_the_rate_limit(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    limit = get_settings().auth_registration_rate_limit_per_hour
    assert limit > 1
    email = _email()
    key = _key()
    assert register(auth_env.client, email, key=key).status_code == 202
    for _ in range(limit - 1):
        assert register(auth_env.client, _email()).status_code == 202

    blocked = register(auth_env.client, _email())
    replay = register(auth_env.client, email, key=key)

    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"
    assert replay.status_code == 202
    assert replay.json()["data"] == {"status": "pending_verification"}
    assert auth_env.scalar("SELECT count(*) FROM users") == limit


def test_registration_key_reuse_with_changed_password_conflicts(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email = _email()
    key = _key()
    assert register(auth_env.client, email, key=key).status_code == 202

    conflict = register(auth_env.client, email, password=OTHER_PASSWORD, key=key)

    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    assert len(sent_emails) == 1
    assert auth_env.scalar("SELECT count(*) FROM users") == 1
    stored = auth_env.scalar("SELECT request_hash FROM auth_idempotency_records")
    assert PASSWORD not in str(stored)
    assert stored != hashlib.sha256(PASSWORD.encode("utf-8")).hexdigest()
    plain = "\x1f".join(("register", email, PASSWORD))
    assert stored != hashlib.sha256(plain.encode("utf-8")).hexdigest()


def test_reset_confirm_key_reuse_with_changed_password_conflicts(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email = _register_verified(auth_env, sent_emails)
    assert request_reset(auth_env.client, email).status_code == 202
    token = sent_emails[-1]["token"]
    key = _key()

    assert confirm_reset(auth_env.client, token, key=key).status_code == 200
    conflict = confirm_reset(auth_env.client, token, password=OTHER_PASSWORD, key=key)

    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    assert login(auth_env.client, email, password=NEW_PASSWORD).status_code == 200
    assert login(auth_env.client, email, password=OTHER_PASSWORD).status_code == 401
    assert login(auth_env.client, email, password=PASSWORD).status_code == 401


def test_lost_response_retry_reuses_token_and_delivery_key(
    auth_env: AuthEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    first_attempt = _install_failing_send(monkeypatch)
    email = _email()
    assert register(auth_env.client, email).status_code == 202
    assert len(first_attempt) == 1
    _make_due(auth_env)

    retry_attempt = _install_working_send(monkeypatch)
    delivered = _retry_due(auth_env)

    assert delivered == 1
    assert len(retry_attempt) == 1
    assert retry_attempt[0]["token"] == first_attempt[0]["token"]
    assert retry_attempt[0]["delivery_id"] == first_attempt[0]["delivery_id"]
    assert retry_attempt[0]["purpose"] == "verify"
    assert auth_env.scalar("SELECT count(*) FROM auth_tokens") == 1
    assert auth_env.scalar("SELECT count(*) FROM auth_tokens WHERE revoked_at IS NOT NULL") == 0
    delivery = auth_env.rows("SELECT status, attempts, last_error FROM auth_email_deliveries")[0]
    assert (delivery["status"], delivery["attempts"], delivery["last_error"]) == (
        "sent",
        2,
        None,
    )
    assert verify(auth_env.client, first_attempt[0]["token"]).status_code == 200


def test_retry_never_sends_a_revoked_token(
    auth_env: AuthEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_failing_send(monkeypatch)
    assert register(auth_env.client, _email()).status_code == 202
    auth_env.execute("UPDATE auth_tokens SET revoked_at = now()")
    _make_due(auth_env)
    retry_attempt = _install_working_send(monkeypatch)

    delivered = _retry_due(auth_env)

    assert delivered == 0
    assert retry_attempt == []
    delivery = auth_env.rows("SELECT status, last_error FROM auth_email_deliveries")[0]
    assert (delivery["status"], delivery["last_error"]) == ("failed", "token_revoked")


def test_retry_never_sends_an_expired_token(
    auth_env: AuthEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_failing_send(monkeypatch)
    assert register(auth_env.client, _email()).status_code == 202
    auth_env.execute("UPDATE auth_tokens SET expires_at = now() - interval '1 minute'")
    _make_due(auth_env)
    retry_attempt = _install_working_send(monkeypatch)

    delivered = _retry_due(auth_env)

    assert delivered == 0
    assert retry_attempt == []
    delivery = auth_env.rows("SELECT status, last_error FROM auth_email_deliveries")[0]
    assert (delivery["status"], delivery["last_error"]) == ("failed", "token_expired")


def test_retry_never_sends_a_consumed_token(
    auth_env: AuthEnv, sent_emails: list[dict[str, str]]
) -> None:
    email = _email()
    assert register(auth_env.client, email).status_code == 202
    assert verify(auth_env.client, sent_emails[0]["token"]).status_code == 200
    auth_env.execute(
        "UPDATE auth_email_deliveries SET status = 'pending', "
        "next_attempt_at = now() - interval '1 minute'"
    )

    delivered = _retry_due(auth_env)

    assert delivered == 0
    assert len(sent_emails) == 1
    delivery = auth_env.rows("SELECT status, last_error FROM auth_email_deliveries")[0]
    assert (delivery["status"], delivery["last_error"]) == ("failed", "token_consumed")


def test_retry_stops_at_the_attempt_ceiling(
    auth_env: AuthEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_failing_send(monkeypatch)
    assert register(auth_env.client, _email()).status_code == 202
    auth_env.execute(
        "UPDATE auth_email_deliveries SET attempts = :max",
        max=get_settings().auth_delivery_max_attempts,
    )
    _make_due(auth_env)
    retry_attempt = _install_working_send(monkeypatch)

    delivered = _retry_due(auth_env)

    assert delivered == 0
    assert retry_attempt == []
    delivery = auth_env.rows("SELECT status, last_error FROM auth_email_deliveries")[0]
    assert (delivery["status"], delivery["last_error"]) == ("failed", "max_attempts")


def test_concurrent_retries_deliver_once(
    auth_env: AuthEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_failing_send(monkeypatch)
    assert register(auth_env.client, _email()).status_code == 202
    _make_due(auth_env)
    attempts: list[str] = []

    async def slow_send(*, recipient: str, purpose: str, token: str, delivery_id: str) -> None:
        attempts.append(delivery_id)
        await asyncio.sleep(0.3)

    monkeypatch.setattr("oxii.modules.auth.mail._send", slow_send)

    async def run_two_workers() -> list[int]:
        first = _mailer(auth_env)
        second = _mailer(auth_env)
        results = await asyncio.gather(
            first.retry_due(limit=10), second.retry_due(limit=10), return_exceptions=True
        )
        return [result for result in results if isinstance(result, int)]

    counted = asyncio.run(run_two_workers())

    assert len(attempts) == 1
    assert sum(counted) == 1
    delivery = auth_env.rows("SELECT status, attempts FROM auth_email_deliveries")[0]
    assert (delivery["status"], delivery["attempts"]) == ("sent", 2)


def test_completion_of_a_superseded_claim_is_discarded(
    auth_env: AuthEnv, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_failing_send(monkeypatch)
    assert register(auth_env.client, _email()).status_code == 202
    _make_due(auth_env)

    async def send_after_foreign_reclaim(
        *, recipient: str, purpose: str, token: str, delivery_id: str
    ) -> None:
        auth_env.execute(
            "UPDATE auth_email_deliveries SET next_attempt_at = now() + interval '1 hour'"
        )

    monkeypatch.setattr("oxii.modules.auth.mail._send", send_after_foreign_reclaim)

    delivered = _retry_due(auth_env)

    assert delivered == 0
    delivery = auth_env.rows(
        "SELECT status, attempts, last_error, next_attempt_at > now() AS leased "
        "FROM auth_email_deliveries"
    )[0]
    assert delivery["status"] == "pending"
    assert delivery["attempts"] == 1
    assert delivery["last_error"] == "RuntimeError"
    assert delivery["leased"] is True
