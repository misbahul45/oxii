from __future__ import annotations

INVITABLE_ROLES: tuple[str, ...] = ("admin", "manager", "staff", "approver", "viewer")
ALL_ROLES: tuple[str, ...] = ("owner", *INVITABLE_ROLES)

ALL_PERMISSIONS: tuple[str, ...] = (
    "team:use",
    "team:invite",
    "team:manage_members",
    "team:manage_roles",
    "team:manage_permissions",
    "team:view_activity",
    "workspace:use",
    "workspace:configure",
    "jobs:read",
    "jobs:write",
    "approvals:review",
    "approvals:decide",
    "policies:manage",
    "audit:read",
)

ALL_PERMISSIONS_SET: frozenset[str] = frozenset(ALL_PERMISSIONS)

BUILTIN_ROLE_PERMS: dict[str, frozenset[str]] = {
    "owner": ALL_PERMISSIONS_SET,
    "admin": frozenset(
        {
            "team:use",
            "team:invite",
            "team:manage_members",
            "team:manage_roles",
            "team:view_activity",
            "workspace:use",
            "workspace:configure",
            "jobs:read",
            "jobs:write",
            "approvals:review",
            "approvals:decide",
            "audit:read",
        }
    ),
    "manager": frozenset(
        {
            "team:view_activity",
            "workspace:use",
            "jobs:read",
            "jobs:write",
            "approvals:review",
        }
    ),
    "approver": frozenset(
        {
            "workspace:use",
            "jobs:read",
            "approvals:review",
            "approvals:decide",
        }
    ),
    "staff": frozenset(
        {
            "workspace:use",
            "jobs:read",
            "jobs:write",
        }
    ),
    "viewer": frozenset(
        {
            "workspace:use",
            "jobs:read",
        }
    ),
}


def _apply_override(effective: set[str], permission: str, granted: bool) -> None:
    if permission not in ALL_PERMISSIONS_SET or permission == "team:manage_permissions":
        return
    if granted:
        effective.add(permission)
    else:
        effective.discard(permission)


def resolve_effective_permissions(
    role: str, overrides: dict[str, bool] | None = None
) -> frozenset[str]:
    base = BUILTIN_ROLE_PERMS.get(role)
    if base is None:
        return frozenset()
    if role == "owner" or not overrides:
        return base
    effective = set(base)
    for permission, granted in overrides.items():
        _apply_override(effective, permission, granted)
    return frozenset(effective)
