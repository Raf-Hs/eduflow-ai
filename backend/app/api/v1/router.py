"""Aggregate API v1 router."""

from fastapi import APIRouter

from app.api.v1 import (
    agents,
    analytics,
    audit,
    auth,
    cases,
    dashboard,
    health,
    reports,
    students,
    workflows,
)

api_router = APIRouter()
for module in (
    health,
    auth,
    dashboard,
    students,
    analytics,
    agents,
    workflows,
    cases,
    reports,
    audit,
):
    api_router.include_router(module.router)
