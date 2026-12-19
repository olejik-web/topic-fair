"""Интеграционные проверки API создания раунда и управления дедлайном."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app import Round, StudentPreference, Topic, User, UserRole, create_access_token, hash_password


def _user(db_session, role: UserRole) -> User:
    user = User(
        email=f"round-admin-{uuid4().hex}@example.com",
        full_name="Пользователь теста",
        password_hash=hash_password("test-password-123"),
        role=role,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    return user


def _headers(user: User) -> dict[str, str]:
    token = create_access_token(str(user.id), user.role.value)
    return {"Authorization": f"Bearer {token}"}


def test_create_round_requires_admin_and_returns_public_fields(client, db_session):
    student = _user(db_session, UserRole.student)
    teacher = _user(db_session, UserRole.teacher)
    admin = _user(db_session, UserRole.admin)
    payload = {"deadline": (datetime.now(UTC) + timedelta(days=2)).isoformat()}

    assert client.post("/api/admin/rounds", json=payload).status_code == 401
    assert client.post("/api/admin/rounds", json=payload, headers=_headers(student)).status_code == 403
    assert client.post("/api/admin/rounds", json=payload, headers=_headers(teacher)).status_code == 403

    response = client.post("/api/admin/rounds", json=payload, headers=_headers(admin))
    assert response.status_code == 201
    assert set(response.json()) == {"id", "deadline", "status"}
    assert response.json()["status"] == "open"
    round_obj = db_session.scalar(select(Round).where(Round.id == response.json()["id"]))
    assert round_obj is not None and round_obj.is_active and round_obj.seed
    assert client.get("/api/round", headers=_headers(admin)).json()["id"] == response.json()["id"]


@pytest.mark.parametrize(
    "payload",
    [
        {"deadline": "2035-01-01T10:00:00"},
        {"deadline": "2000-01-01T10:00:00+00:00"},
        {"deadline": "2035-01-01T10:00:00+00:00", "seed": "client-seed"},
    ],
)
def test_create_round_rejects_invalid_deadline_or_extra_fields(client, db_session, payload):
    admin = _user(db_session, UserRole.admin)
    response = client.post("/api/admin/rounds", json=payload, headers=_headers(admin))
    assert response.status_code == 422


def test_create_round_rejects_second_active_round_without_mutation(client, db_session):
    admin = _user(db_session, UserRole.admin)
    original = Round(deadline=datetime.now(UTC) + timedelta(days=1), status="open", is_active=True)
    db_session.add(original)
    db_session.commit()

    response = client.post(
        "/api/admin/rounds",
        json={"deadline": (datetime.now(UTC) + timedelta(days=3)).isoformat()},
        headers=_headers(admin),
    )
    assert response.status_code == 409
    assert response.json()["detail"] == "active_round_exists"
    db_session.refresh(original)
    assert original.is_active and original.status == "open"


def test_concurrent_create_keeps_exactly_one_active_round(client, db_session):
    admin = _user(db_session, UserRole.admin)
    headers = _headers(admin)

    def create_one(_index):
        return client.post(
            "/api/admin/rounds",
            json={"deadline": (datetime.now(UTC) + timedelta(days=2)).isoformat()},
            headers=headers,
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        statuses = list(executor.map(create_one, range(2)))

    assert sorted(statuses) == [201, 409]
    assert db_session.scalar(select(func.count()).select_from(Round).where(Round.is_active)) == 1


def test_admin_can_change_deadline_and_close_round(client, db_session):
    admin = _user(db_session, UserRole.admin)
    round_obj = Round(deadline=datetime.now(UTC) + timedelta(days=1), status="open", is_active=True)
    db_session.add(round_obj)
    db_session.commit()
    url = f"/api/admin/rounds/{round_obj.id}"

    future = datetime.now(UTC) + timedelta(days=4)
    response = client.patch(url, json={"deadline": future.isoformat()}, headers=_headers(admin))
    assert response.status_code == 200
    db_session.refresh(round_obj)
    assert round_obj.deadline == future and round_obj.status == "open"

    past = datetime.now(UTC) - timedelta(minutes=1)
    response = client.patch(url, json={"deadline": past.isoformat()}, headers=_headers(admin))
    assert response.status_code == 200
    db_session.refresh(round_obj)
    assert round_obj.status == "closed" and round_obj.is_active


def test_patch_rejects_closed_or_allocated_round_and_invalid_payload(client, db_session):
    admin = _user(db_session, UserRole.admin)
    round_obj = Round(deadline=datetime.now(UTC) + timedelta(days=1), status="open", is_active=True)
    db_session.add(round_obj)
    db_session.commit()
    url = f"/api/admin/rounds/{round_obj.id}"

    assert client.patch(url, json={}, headers=_headers(admin)).status_code == 422
    assert (
        client.patch(
            url,
            json={"deadline": "2035-01-01T10:00:00+00:00", "status": "closed"},
            headers=_headers(admin),
        ).status_code
        == 422
    )

    round_obj.status = "closed"
    db_session.commit()
    response = client.patch(
        url,
        json={"deadline": (datetime.now(UTC) + timedelta(days=3)).isoformat()},
        headers=_headers(admin),
    )
    assert response.status_code == 409
    assert response.json()["detail"] == "round_closed"

    round_obj.status = "open"
    round_obj.allocation_run_at = datetime.now(UTC)
    db_session.commit()
    response = client.patch(
        url,
        json={"deadline": (datetime.now(UTC) + timedelta(days=5)).isoformat()},
        headers=_headers(admin),
    )
    assert response.status_code == 409
    assert response.json()["detail"] == "round_already_allocated"


def test_patch_requires_admin_and_returns_not_found_for_missing_round(client, db_session):
    student = _user(db_session, UserRole.student)
    teacher = _user(db_session, UserRole.teacher)
    admin = _user(db_session, UserRole.admin)
    url = f"/api/admin/rounds/{uuid4()}"
    payload = {"deadline": (datetime.now(UTC) + timedelta(days=2)).isoformat()}

    assert client.patch(url, json=payload).status_code == 401
    assert client.patch(url, json=payload, headers=_headers(student)).status_code == 403
    assert client.patch(url, json=payload, headers=_headers(teacher)).status_code == 403
    response = client.patch(url, json=payload, headers=_headers(admin))
    assert response.status_code == 404
    assert response.json()["detail"] == "round_not_found"


def test_closed_active_round_still_runs_lazy_student_result(client, db_session):
    admin = _user(db_session, UserRole.admin)
    teacher = _user(db_session, UserRole.teacher)
    student = _user(db_session, UserRole.student)
    round_obj = Round(deadline=datetime.now(UTC) + timedelta(days=1), status="open", is_active=True)
    db_session.add(round_obj)
    db_session.commit()
    topic = Topic(title="Тема теста", slots=1, owner_id=teacher.id, round_id=round_obj.id)
    db_session.add(topic)
    db_session.commit()
    db_session.add(StudentPreference(user_id=student.id, round_id=round_obj.id, topic_id=topic.id, rank=1))
    db_session.commit()

    patched = client.patch(
        f"/api/admin/rounds/{round_obj.id}",
        json={"deadline": (datetime.now(UTC) - timedelta(minutes=1)).isoformat()},
        headers=_headers(admin),
    )
    assert patched.status_code == 200 and patched.json()["status"] == "closed"
    assert client.get("/api/round", headers=_headers(admin)).json()["id"] == str(round_obj.id)

    result = client.get("/api/me/result", headers=_headers(student))
    assert result.status_code == 200, result.text
    db_session.refresh(round_obj)
    assert round_obj.allocation_run_at is not None
