"""Role-based access control definitions."""

from enum import StrEnum


class Role(StrEnum):
    ADMIN = "admin"
    ADVISOR = "advisor"
    ANALYST = "analyst"
    VIEWER = "viewer"


ROLE_HIERARCHY: dict[Role, int] = {
    Role.VIEWER: 1,
    Role.ANALYST: 2,
    Role.ADVISOR: 3,
    Role.ADMIN: 4,
}

PERMISSIONS: dict[Role, set[str]] = {
    Role.VIEWER: {"dashboard:read", "students:read", "analytics:read"},
    Role.ANALYST: {
        "dashboard:read",
        "students:read",
        "analytics:read",
        "reports:read",
        "reports:generate",
        "agents:use",
    },
    Role.ADVISOR: {
        "dashboard:read",
        "students:read",
        "analytics:read",
        "reports:read",
        "reports:generate",
        "agents:use",
        "cases:read",
        "cases:review",
        "workflows:run",
        "agents:execute",
    },
    Role.ADMIN: {
        "dashboard:read",
        "students:read",
        "analytics:read",
        "reports:read",
        "reports:generate",
        "agents:use",
        "agents:execute",
        "cases:read",
        "cases:review",
        "workflows:run",
        "users:manage",
        "audit:read",
    },
}


def has_permission(role: str, permission: str) -> bool:
    try:
        parsed = Role(role)
    except ValueError:
        return False
    return permission in PERMISSIONS[parsed]


def outranks(actor: str, target: str) -> bool:
    try:
        return ROLE_HIERARCHY[Role(actor)] >= ROLE_HIERARCHY[Role(target)]
    except ValueError:
        return False
