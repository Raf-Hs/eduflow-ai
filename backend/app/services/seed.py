"""Demo identities for local development.

These are synthetic accounts, not OULAD records. Passwords are for the local
demo only and are documented in the README. Production deployments must
provision identities through an institutional identity provider.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.security.auth import hash_password

DEMO_USERS = [
    {
        "email": "admin@eduflow.demo",
        "full_name": "Demo Administrator",
        "password": "Admin123!",
        "role": "admin",
    },
    {
        "email": "advisor@eduflow.demo",
        "full_name": "Demo Academic Advisor",
        "password": "Advisor123!",
        "role": "advisor",
    },
    {
        "email": "analyst@eduflow.demo",
        "full_name": "Demo Analyst",
        "password": "Analyst123!",
        "role": "analyst",
    },
    {
        "email": "viewer@eduflow.demo",
        "full_name": "Demo Viewer",
        "password": "Viewer123!",
        "role": "viewer",
    },
]


def seed_demo_users(db: Session) -> int:
    created = 0
    for spec in DEMO_USERS:
        existing = db.scalar(select(User).where(User.email == spec["email"]))
        if existing:
            continue
        db.add(
            User(
                email=spec["email"],
                full_name=spec["full_name"],
                hashed_password=hash_password(spec["password"]),
                role=spec["role"],
            )
        )
        created += 1
    if created:
        db.commit()
    return created
