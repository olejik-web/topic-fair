"""Интеграционные тесты подключения ядра распределения к API (ALLOCATION-API-01).

Проверяют: зерно раунда, запуск после дедлайна, сохранение результата, ``GET /api/me/result``
и объяснения по темам выше полученной (BR-06, UC-03). Нужна тестовая PostgreSQL с миграциями.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app import (
    AllocationResult,
    Round,
    SessionLocal,
    StudentPreference,
    Topic,
    User,
    UserRole,
    create_access_token,
    hash_password,
)
from app.services.allocation import TopicInput, allocate, find_blocking_pairs

STUDENT = UserRole.student
TEACHER = UserRole.teacher
ADMIN = UserRole.admin


def _make_user(role: UserRole, name: str) -> User:
    return User(
        email=f"alloc-{uuid4().hex}@example.com",
        full_name=name,
        password_hash=hash_password("test-password-123"),
        role=role,
        is_active=True,
    )


def _token(user: User) -> str:
    return create_access_token(str(user.id), user.role.value)


def _auth(user: User) -> dict:
    return {"Authorization": f"Bearer {_token(user)}"}


def _prefs(db, round_obj: Round, student: User, topics: list[Topic]) -> None:
    db.add_all(
        [
            StudentPreference(
                user_id=student.id,
                round_id=round_obj.id,
                topic_id=topic.id,
                rank=rank,
            )
            for rank, topic in enumerate(topics, start=1)
        ]
    )


def _cleanup(users, round_ids) -> None:
    with SessionLocal() as db:
        db.query(AllocationResult).filter(AllocationResult.round_id.in_(round_ids)).delete(synchronize_session=False)
        db.query(StudentPreference).filter(StudentPreference.round_id.in_(round_ids)).delete(synchronize_session=False)
        db.query(Topic).filter(Topic.round_id.in_(round_ids)).delete(synchronize_session=False)
        db.query(Round).filter(Round.id.in_(round_ids)).delete(synchronize_session=False)
        db.query(User).filter(User.id.in_([user.id for user in users])).delete(synchronize_session=False)
        db.commit()


@pytest.fixture
def scenario():
    """Раунд с прошедшим дедлайном: тема t1 с кандидатом преподавателя, тема t2 без кандидатов."""
    now = datetime.now(UTC)
    with SessionLocal() as db:
        teacher = _make_user(TEACHER, "Преподаватель распределения")
        student_a = _make_user(STUDENT, "Студент А")
        student_b = _make_user(STUDENT, "Студент Б")
        student_c = _make_user(STUDENT, "Студент В")
        student_d = _make_user(STUDENT, "Студент Г")
        admin = _make_user(ADMIN, "Администратор")
        round_obj = Round(deadline=now - timedelta(minutes=5), status="open", is_active=True)
        db.add_all([teacher, student_a, student_b, student_c, student_d, admin, round_obj])
        db.commit()

        topic_1 = Topic(
            title="Тема с кандидатом",
            slots=1,
            owner_id=teacher.id,
            round_id=round_obj.id,
            candidate_prefs=[str(student_b.id)],
        )
        topic_2 = Topic(title="Свободная тема", slots=1, owner_id=teacher.id, round_id=round_obj.id)
        db.add_all([topic_1, topic_2])
        db.commit()

        _prefs(db, round_obj, student_a, [topic_1, topic_2])
        _prefs(db, round_obj, student_b, [topic_1])
        _prefs(db, round_obj, student_c, [topic_1])
        db.commit()

        rows = {
            "teacher": teacher,
            "student_a": student_a,
            "student_b": student_b,
            "student_c": student_c,
            "student_d": student_d,
            "admin": admin,
            "round": round_obj,
            "topic_1": topic_1,
            "topic_2": topic_2,
        }
        try:
            yield rows
        finally:
            _cleanup(
                [teacher, student_a, student_b, student_c, student_d, admin],
                [round_obj.id],
            )


def test_result_requires_student_role(client, scenario):
    """Преподаватель и администратор не видят результат студента, без токена — 401."""
    assert client.get("/api/me/result").status_code == 401
    assert client.get("/api/me/result", headers=_auth(scenario["teacher"])).status_code == 403
    assert client.get("/api/me/result", headers=_auth(scenario["admin"])).status_code == 403


def test_result_before_deadline_is_conflict(client, scenario):
    """До дедлайна результат не показывается: 409, распределение не запускается."""
    with SessionLocal() as db:
        db.query(Round).filter(Round.id == scenario["round"].id).update(
            {Round.deadline: datetime.now(UTC) + timedelta(days=1)}
        )
        db.commit()
        try:
            response = client.get("/api/me/result", headers=_auth(scenario["student_a"]))
            assert response.status_code == 409, response.text
            assert response.json()["detail"]["code"] == "deadline_not_reached"
            refreshed = db.get(Round, scenario["round"].id)
            assert refreshed.allocation_run_at is None
            assert db.scalar(
                select(func.count())
                .select_from(AllocationResult)
                .where(AllocationResult.round_id == scenario["round"].id)
            ) == 0
        finally:
            db.query(Round).filter(Round.id == scenario["round"].id).update(
                {Round.deadline: datetime.now(UTC) - timedelta(minutes=5)}
            )
            db.commit()


def test_assigned_student_sees_explanations_above_received(client, scenario):
    """Студент А получает вторую тему и видит, почему не досталась первая (BR-06)."""
    response = client.get("/api/me/result", headers=_auth(scenario["student_a"]))
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["status"] == "assigned"
    assert body["topic_id"] == str(scenario["topic_2"].id)
    assert body["topic_title"] == "Свободная тема"
    assert body["supervisor"] == "Преподаватель распределения"
    assert body["rank_received"] == 2

    assert len(body["explanations"]) == 1
    explanation = body["explanations"][0]
    assert explanation["topic_id"] == str(scenario["topic_1"].id)
    assert explanation["topic_title"] == "Тема с кандидатом"
    assert explanation["rank_in_list"] == 1
    assert explanation["slots"] == 1
    assert explanation["applicants"] == 3
    assert explanation["your_position"] in (2, 3)
    assert explanation["last_admitted_position"] == 1
    assert explanation["last_admitted_basis"] == "teacher"
    assert explanation["your_basis"] == "lottery"
    assert "1 место занято" in explanation["reason"]
    assert "из 3" in explanation["reason"]
    assert "предпочтение преподавателя" in explanation["reason"]


def test_unassigned_student_gets_explanation_for_every_topic(client, scenario):
    """Студент В не получил тему: объяснение по единственной теме списка."""
    response = client.get("/api/me/result", headers=_auth(scenario["student_c"]))
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["status"] == "unassigned"
    assert body["topic_id"] is None
    assert body["topic_title"] is None
    assert body["rank_received"] is None
    assert [item["topic_id"] for item in body["explanations"]] == [str(scenario["topic_1"].id)]


def test_student_without_preferences_has_no_result(client, scenario):
    """Студент без сохранённого списка не участвует в распределении: 404."""
    response = client.get("/api/me/result", headers=_auth(scenario["student_d"]))
    assert response.status_code == 404, response.text
    assert response.json()["detail"]["code"] == "no_participation"


def test_no_active_round_returns_no_round_code(client, scenario):
    """Без активного раунда 404 с кодом no_round, а не отказ по участию."""
    with SessionLocal() as db:
        db.query(Round).filter(Round.id == scenario["round"].id).update({Round.is_active: False})
        db.commit()
        try:
            response = client.get("/api/me/result", headers=_auth(scenario["student_a"]))
            assert response.status_code == 404, response.text
            assert response.json()["detail"]["code"] == "no_round"
        finally:
            db.query(Round).filter(Round.id == scenario["round"].id).update({Round.is_active: True})
            db.commit()


def test_allocation_runs_once_and_is_saved(client, scenario):
    """Повторные запросы отдают сохранённый результат, распределение не пересчитывается."""
    first = client.get("/api/me/result", headers=_auth(scenario["student_a"]))
    assert first.status_code == 200, first.text

    with SessionLocal() as db:
        run_at = db.get(Round, scenario["round"].id).allocation_run_at
        assert run_at is not None
        stored = db.scalar(
            select(func.count())
            .select_from(AllocationResult)
            .where(AllocationResult.round_id == scenario["round"].id)
        )
        assert stored == 3  # А, Б и В участвовали; Г список не сохранял

        # Меняем список после расчёта: сохранённый результат не должен измениться.
        db.query(StudentPreference).filter(StudentPreference.user_id == scenario["student_a"].id).delete(
            synchronize_session=False
        )
        db.add(
            StudentPreference(
                user_id=scenario["student_a"].id,
                round_id=scenario["round"].id,
                topic_id=scenario["topic_2"].id,
                rank=1,
            )
        )
        db.commit()

    second = client.get("/api/me/result", headers=_auth(scenario["student_a"]))
    assert second.status_code == 200, second.text
    assert second.json() == first.json()
    with SessionLocal() as db:
        assert db.get(Round, scenario["round"].id).allocation_run_at == run_at


def test_saved_allocation_is_stable_and_has_no_blocking_pairs(client, scenario):
    """Сохранённое распределение совпадает с ядром на тех же данных и не имеет блокирующих пар."""
    for key in ("student_a", "student_b", "student_c"):
        assert client.get("/api/me/result", headers=_auth(scenario[key])).status_code == 200

    with SessionLocal() as db:
        rows = db.execute(
            select(AllocationResult.user_id, AllocationResult.topic_id).where(
                AllocationResult.round_id == scenario["round"].id
            )
        ).all()
        saved = {str(user_id): (str(topic_id) if topic_id else None) for user_id, topic_id in rows}

        topics = list(db.scalars(select(Topic).where(Topic.round_id == scenario["round"].id)))
        prefs = db.execute(
            select(StudentPreference.user_id, StudentPreference.topic_id)
            .where(StudentPreference.round_id == scenario["round"].id)
            .order_by(StudentPreference.user_id, StudentPreference.rank)
        ).all()
        students: dict[str, list[str]] = {}
        for user_id, topic_id in prefs:
            students.setdefault(str(user_id), []).append(str(topic_id))

        seed = db.get(Round, scenario["round"].id).seed
        assert seed

    topic_inputs = [
        TopicInput(id=str(topic.id), slots=topic.slots, candidate_prefs=tuple(topic.candidate_prefs or ()))
        for topic in topics
    ]
    recomputed = allocate(students, topic_inputs, seed)
    assert saved == {student: value for student, value in recomputed.assignment.items()}
    assert find_blocking_pairs(students, topic_inputs, seed, saved) == []

    # Квоты соблюдены: на тему не больше slots студентов.
    slots = {str(topic.id): topic.slots for topic in topics}
    for topic_id in saved.values():
        if topic_id is not None:
            assert sum(1 for value in saved.values() if value == topic_id) <= slots[topic_id]
