"""Проверки устойчивости аутентификации и авторизации (RBAC-JWT-TESTS-01).

Тесты перенесены из раннего варианта RBAC-01 и дополняют ``test_auth.py``: подделка подписи и алгоритма,
обязательные claims и их типы, отзыв доступа и смена роли для уже выданного токена, проверка прав
бизнес-маршрутов через HTTP. Токены строятся из настоящего токена демо-пользователя, поэтому проверка
не проходит «случайно» из-за несуществующего пользователя. Нужна тестовая PostgreSQL с миграциями.
"""

from uuid import uuid4

import jwt
import pytest

from app import SessionLocal, hash_password
from app.config import settings
from app.models import User, UserRole

STUDENT = ("student@example.com", "student123")
TEACHER = ("teacher@example.com", "teacher123")
ADMIN = ("admin@example.com", "admin123")
ROLE_BY_EMAIL = {STUDENT[0]: "student", TEACHER[0]: "teacher", ADMIN[0]: "admin"}
REQUIRED_CLAIMS = ["sub", "exp", "iat"]


def _login(client, email: str, password: str) -> dict:
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _student_payload(client) -> dict:
    token = _login(client, *STUDENT)["token"]
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])


def _assert_unauthorized(response) -> None:
    assert response.status_code == 401, response.text
    assert response.headers.get("www-authenticate") == "Bearer"


def test_me_rejects_wrong_signature(client):
    token = jwt.encode(
        _student_payload(client), settings.jwt_secret + "-different-key", algorithm=settings.jwt_algorithm
    )

    _assert_unauthorized(client.get("/api/auth/me", headers=_auth(token)))


def test_me_rejects_wrong_algorithm(client):
    token = jwt.encode(_student_payload(client), settings.jwt_secret, algorithm="HS512")

    _assert_unauthorized(client.get("/api/auth/me", headers=_auth(token)))


@pytest.mark.parametrize("claim", REQUIRED_CLAIMS)
def test_me_rejects_missing_required_claim(client, claim):
    payload = _student_payload(client)
    del payload[claim]
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)

    _assert_unauthorized(client.get("/api/auth/me", headers=_auth(token)))


@pytest.mark.parametrize("claim", REQUIRED_CLAIMS)
@pytest.mark.parametrize("value", [None, [], {}], ids=["null", "array", "object"])
def test_me_rejects_invalid_claim_type(client, claim, value):
    payload = _student_payload(client)
    payload[claim] = value
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)

    _assert_unauthorized(client.get("/api/auth/me", headers=_auth(token)))


@pytest.fixture
def temp_user():
    """Создаёт временного пользователя с заданной ролью и удаляет его после теста."""
    created: list = []
    password = "test-password-123"

    def factory(role: UserRole) -> tuple[str, str, object]:
        email = f"test-{uuid4().hex}@example.com"
        with SessionLocal() as db:
            user = User(
                email=email,
                full_name="Test User",
                password_hash=hash_password(password),
                role=role,
                is_active=True,
            )
            db.add(user)
            db.commit()
            created.append(user.id)
            return email, password, user.id

    yield factory

    with SessionLocal() as db:
        for user_id in created:
            user = db.get(User, user_id)
            if user is not None:
                db.delete(user)
        db.commit()


@pytest.mark.parametrize("operation", ["deactivate", "delete"])
def test_revoked_user_loses_access_with_existing_token(client, temp_user, operation):
    email, password, user_id = temp_user(UserRole.student)
    headers = _auth(_login(client, email, password)["token"])
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    with SessionLocal() as db:
        user = db.get(User, user_id)
        if operation == "deactivate":
            user.is_active = False
        else:
            db.delete(user)
        db.commit()

    for path in ["/api/auth/me", "/api/me/preferences"]:
        _assert_unauthorized(client.get(path, headers=headers))


@pytest.mark.parametrize(
    ("old_role", "new_role", "before", "after"),
    [
        (UserRole.teacher, UserRole.student, 200, 403),
        (UserRole.student, UserRole.teacher, 403, 200),
    ],
)
def test_role_change_applies_to_existing_token(client, temp_user, old_role, new_role, before, after):
    email, password, user_id = temp_user(old_role)
    headers = _auth(_login(client, email, password)["token"])
    assert client.get("/api/topics", headers=headers).status_code == before

    with SessionLocal() as db:
        db.get(User, user_id).role = new_role
        db.commit()

    assert client.get("/api/topics", headers=headers).status_code == after


@pytest.mark.parametrize(
    ("credentials", "path", "allowed_roles"),
    [
        (STUDENT, "/api/round", {"student", "teacher", "admin"}),
        (TEACHER, "/api/round", {"student", "teacher", "admin"}),
        (ADMIN, "/api/round", {"student", "teacher", "admin"}),
        (TEACHER, "/api/topics", {"teacher"}),
        (STUDENT, "/api/topics", {"teacher"}),
        (ADMIN, "/api/topics", {"teacher"}),
        (STUDENT, "/api/topics/available", {"student"}),
        (TEACHER, "/api/topics/available", {"student"}),
        (ADMIN, "/api/topics/available", {"student"}),
        (STUDENT, "/api/me/preferences", {"student"}),
        (TEACHER, "/api/me/preferences", {"student"}),
        (ADMIN, "/api/me/preferences", {"student"}),
    ],
    ids=lambda value: value[0].split("@")[0] if isinstance(value, tuple) else None,
)
def test_business_route_permissions_over_http(client, credentials, path, allowed_roles):
    token = _login(client, *credentials)["token"]

    response = client.get(path, headers=_auth(token))

    if ROLE_BY_EMAIL[credentials[0]] in allowed_roles:
        # 404 допустим, если в тестовой БД ещё нет активного раунда.
        assert response.status_code in {200, 404}, f"{path}: {response.status_code} {response.text}"
    else:
        assert response.status_code == 403, f"{path}: {response.status_code} {response.text}"
