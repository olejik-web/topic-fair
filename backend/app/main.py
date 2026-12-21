"""Точка входа FastAPI: логи, CORS, health, роутеры."""

import logging
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from .config import settings
from .db import engine
from .routers import auth, preferences, results, topics
from .routers import round as round_router


def configure_logging() -> None:
    """Структурированные JSON-логи через structlog."""
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


log = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    log.info("app_startup")
    yield
    log.info("app_shutdown")


app = FastAPI(title="Ярмарка тем API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(topics.router)
app.include_router(round_router.router)
app.include_router(round_router.admin_router)
app.include_router(preferences.router)
app.include_router(results.router)


@app.get("/health", tags=["health"])
def health() -> dict:
    """Проверка живости сервиса. Отвечает 200 даже без БД, статус БД — в поле db."""
    db_status = "ok"
    try:
        with engine.connect() as connection:
            connection.execute(text("select 1"))
    except Exception:  # noqa: BLE001 — health не должен падать из-за БД
        db_status = "down"
    log.info("health_check", db=db_status)
    return {"status": "ok", "db": db_status}
