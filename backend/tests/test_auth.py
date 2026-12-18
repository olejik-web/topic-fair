"""Тесты аутентификации и прав по ролям."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
import pytest
from fastapi import Depends

from app.config import settings
from app.deps import require_roles
from app.main import app
from app.models import User, UserRole


# Тестовый маршрут, доступный только преподавателю: демонстрация прав по ролям.
@app.get("/api/_test/teacher-only", include_in_schema=False)
def _teacher_only(user: Annotated[User, Depends(require_roles(UserRole.teacher))]):
    return {"ok": True}


def _login(client, email: str, password: str) -> dict:
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_login_student(client):
    data = _login(client, "student@example.com", "student123")
    assert data["token"]
    assert data["user"]["role"] == "student"
    assert data["user"]["name"]


def test_login_teacher(client):
    data = _login(client, "teacher@example.com", "teacher123")
    assert data["user"]["role"] == "teacher"


def test_login_admin(client):
    data = _login(client, "admin@example.com", "admin123")
    assert data["user"]["role"] == "admin"


def test_login_wrong_password(client):
    response = client.post("/api/auth/login", json={"email": "student@example.com", "password": "wrong"})
    assert response.status_code == 401


def test_login_unknown_email(client):
    response = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "whatever"})
    assert response.status_code == 401


def test_me_requires_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_invalid_token_returns_401_not_500(client):
    response = client.get("/api/auth/me", headers=_auth("invalid-token"))
    assert response.status_code == 401


def test_me_rejects_token_without_exp(client):
    token = jwt.encode(
        {"sub": "00000000-0000-0000-0000-000000000001"}, settings.jwt_secret, algorithm=settings.jwt_algorithm
    )
    response = client.get("/api/auth/me", headers=_auth(token))
    assert response.status_code == 401


def test_me_rejects_token_without_sub(client):
    token = jwt.encode(
        {"exp": datetime.now(UTC) + timedelta(minutes=5)},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    response = client.get("/api/auth/me", headers=_auth(token))
    assert response.status_code == 401


def test_me_rejects_token_with_non_string_sub(client):
    token = jwt.encode(
        {"sub": 12345, "exp": datetime.now(UTC) + timedelta(minutes=5)},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    response = client.get("/api/auth/me", headers=_auth(token))
    assert response.status_code == 401


def test_me_rejects_token_with_invalid_exp(client):
    token = jwt.encode(
        {"sub": "00000000-0000-0000-0000-000000000001", "exp": "not-a-timestamp"},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    response = client.get("/api/auth/me", headers=_auth(token))
    assert response.status_code == 401


def test_me_rejects_expired_token(client):
    expired_at = datetime.now(UTC) - timedelta(minutes=5)
    token = jwt.encode(
        {"sub": "00000000-0000-0000-0000-000000000001", "exp": expired_at},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    response = client.get("/api/auth/me", headers=_auth(token))
    assert response.status_code == 401


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/round"),
        ("POST", "/api/topics"),
        ("GET", "/api/topics"),
        ("GET", "/api/topics/available"),
        ("GET", "/api/me/preferences"),
        ("POST", "/api/me/preferences"),
    ],
)
def test_business_routes_require_auth(client, method, path):
    if method == "GET":
        response = client.get(path)
    else:
        response = client.post(path, json={})

    assert response.status_code == 401, f"{method} {path}: {response.status_code}"
    assert "Bearer" in response.headers.get("www-authenticate", "")


def test_me_returns_current_user(client):
    token = _login(client, "teacher@example.com", "teacher123")["token"]
    response = client.get("/api/auth/me", headers=_auth(token))
    assert response.status_code == 200
    assert response.json()["email"] == "teacher@example.com"
    assert response.json()["role"] == "teacher"


def test_role_guard_forbids_student(client):
    token = _login(client, "student@example.com", "student123")["token"]
    assert client.get("/api/_test/teacher-only", headers=_auth(token)).status_code == 403


def test_role_guard_allows_teacher(client):
    token = _login(client, "teacher@example.com", "teacher123")["token"]
    assert client.get("/api/_test/teacher-only", headers=_auth(token)).status_code == 200
