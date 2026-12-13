"""EduFlow AI FastAPI application."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import SessionLocal, init_db
from app.core.logging import configure_logging
from app.security.rate_limit import RateLimitMiddleware
from app.services.data_catalog import DataUnavailable
from app.services.prediction import ModelUnavailable
from app.services.seed import seed_demo_users

configure_logging()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    if settings.seed_demo_users:
        with SessionLocal() as db:
            created = seed_demo_users(db)
            if created:
                configure_logging()
    yield


app = FastAPI(
    title="EduFlow AI",
    version="1.0.0",
    description=(
        "Agentic AI platform for academic operations and student success. "
        "Built on the Open University Learning Analytics Dataset (CC BY 4.0). "
        "Risk indicators are decision support, not judgments about students."
    ),
    lifespan=lifespan,
    contact={"name": "EduFlow AI", "url": "https://github.com/Raf-Hs/eduflow-ai"},
    license_info={"name": "MIT", "url": "https://opensource.org/licenses/MIT"},
)

app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _error(code: str, message: object, status_code: int, details: object = None) -> JSONResponse:
    body: dict[str, Any] = {"error": {"code": code, "message": str(message)}}
    if details is not None:
        body["error"]["details"] = details
    return JSONResponse(status_code=status_code, content=jsonable_encoder(body))


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    codes = {401: "unauthorized", 403: "forbidden", 404: "not_found", 409: "conflict", 429: "rate_limited"}
    return _error(codes.get(exc.status_code, "http_error"), exc.detail, exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    return _error("validation_error", "Request validation failed", 422, exc.errors())


@app.exception_handler(DataUnavailable)
async def data_unavailable_handler(_: Request, exc: DataUnavailable) -> JSONResponse:
    return _error("data_unavailable", exc, 503)


@app.exception_handler(ModelUnavailable)
async def model_unavailable_handler(_: Request, exc: ModelUnavailable) -> JSONResponse:
    return _error("model_unavailable", exc, 503)


@app.exception_handler(SQLAlchemyError)
async def database_error_handler(_: Request, exc: SQLAlchemyError) -> JSONResponse:
    return _error("database_error", "A database error occurred", 500)


@app.get("/", tags=["meta"])
def root() -> dict[str, str]:
    return {
        "service": settings.app_name,
        "version": "1.0.0",
        "docs": "/docs",
        "api": settings.api_v1_prefix,
        "repository": "https://github.com/Raf-Hs/eduflow-ai",
    }


app.include_router(api_router, prefix=settings.api_v1_prefix)
