import pytest
from starlette.types import Message, Scope

from main import create_app
from oxii.api.middleware import resolve_workspace_route

ROUTES = (
    ("GET", "notifications"),
    ("POST", "notifications/requests"),
    ("POST", "notifications/preferences"),
    ("POST", "approval/requests"),
    ("POST", "automation-policy/requests"),
    ("POST", "approvals/{approval_id}/revision"),
    ("POST", "automation/policies/{policy_id}/activate"),
)


def test_workspace_and_account_contracts_are_distinct() -> None:
    paths = create_app().openapi()["paths"]
    for method, path in ROUTES:
        account = paths[f"/api/v1/{path}"][method.lower()]
        workspace = paths[f"/api/v1/workspace/{path}"][method.lower()]
        assert account["operationId"] != workspace["operationId"]


@pytest.mark.parametrize(("method", "path"), ROUTES)
@pytest.mark.parametrize("legacy", [False, True])
async def test_compatibility_preserves_body_and_identity(method, path, legacy) -> None:
    path = path.format(approval_id="a", policy_id="b")
    body = b'{"workspace_slug":"shop"}' if legacy else b'{"reason":"workspace_slug"}'
    scope: Scope = {
        "method": method,
        "path": f"/api/v1/{path}",
        "query_string": b"workspace_slug=shop" if legacy else b"",
        "headers": [(b"authorization", b"Bearer example"), (b"idempotency-key", b"abc")],
    }
    chunks = iter([body[:5], body[5:]])

    async def receive() -> Message:
        part = next(chunks)
        return {"type": "http.request", "body": part, "more_body": len(part) == 5}

    resolved, replay = await resolve_workspace_route(scope, receive)
    expected = f"/api/v1/workspace/{path}" if legacy else scope["path"]
    assert resolved["path"] == expected
    assert resolved["headers"] == scope["headers"]
    assert resolved["query_string"] == scope["query_string"]
    if method == "POST":
        assert (await replay())["body"] == body
    if legacy:
        assert resolved["raw_path"] == expected.encode()
        assert (await resolve_workspace_route(resolved, receive))[0] == resolved
