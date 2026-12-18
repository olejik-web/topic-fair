"""Общие фикстуры тестов. Значения по умолчанию совпадают с docker-compose."""

import os

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://app:app@localhost:55432/app")
os.environ.setdefault("JWT_SECRET", "test-secret-for-testing-at-least-32-chars")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:5173")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db_session() -> Session:
    """Фикстура сессии БД для тестов с доступом к базе."""
    # Создаем все таблицы
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
        conn.commit()

    session = SessionLocal()
    try:
        # Создаем все таблицы (для тестовой БД)
        Base.metadata.create_all(bind=engine)
        yield session
    finally:
        session.rollback()
        session.close()
        # Очищаем все таблицы после теста
        Base.metadata.drop_all(bind=engine)

