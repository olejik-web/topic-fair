"""Интеграционные проверки изоляции, дедлайна и транзакций RBAC-01."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Event
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app import PreferenceChange, Round, SessionLocal, StudentPreference, Topic, User, UserRole, hash_password
from app.security import create_access_token


def _make_user(role: UserRole) -> User:
    return User(
        email=f"rbac-{uuid4().hex}@example.com",
        full_name=f"RBAC {role.value}",
        password_hash=hash_password("test-password-123"),
        role=role,
        is_active=True,
    )


def _token(user: User) -> str:
    return create_access_token(str(user.id), user.role.value)


@pytest.fixture
def scenario():
    now = datetime.now(UTC)
    with SessionLocal() as db:
        teacher_a, teacher_b = _make_user(UserRole.teacher), _make_user(UserRole.teacher)
        student_a, student_b = _make_user(UserRole.student), _make_user(UserRole.student)
        admin = _make_user(UserRole.admin)
        current_round = Round(deadline=now + timedelta(days=1), status="open", is_active=True)
        old_round = Round(deadline=now + timedelta(days=1), status="open", is_active=False)
        db.add_all([teacher_a, teacher_b, student_a, student_b, admin, current_round, old_round])
        db.commit()
        rows = {
            "teacher_a": teacher_a,
            "teacher_b": teacher_b,
            "student_a": student_a,
            "student_b": student_b,
            "admin": admin,
            "round": current_round,
            "old_round": old_round,
        }
        rows["tokens"] = {key: _token(value) for key, value in rows.items() if isinstance(value, User)}
        try:
            yield rows
        finally:
            with SessionLocal() as cleanup:
                cleanup.query(PreferenceChange).filter(
                    PreferenceChange.user_id.in_([student_a.id, student_b.id])
                ).delete(synchronize_session=False)
                cleanup.query(StudentPreference).filter(
                    StudentPreference.user_id.in_([student_a.id, student_b.id])
                ).delete(synchronize_session=False)
                cleanup.query(Topic).filter(Topic.owner_id.in_([teacher_a.id, teacher_b.id])).delete(
                    synchronize_session=False
                )
                cleanup.query(PreferenceChange).filter(
                    PreferenceChange.round_id.in_([current_round.id, old_round.id])
                ).delete(synchronize_session=False)
                cleanup.query(StudentPreference).filter(
                    StudentPreference.round_id.in_([current_round.id, old_round.id])
                ).delete(synchronize_session=False)
                cleanup.query(Round).filter(Round.id.in_([current_round.id, old_round.id])).delete(
                    synchronize_session=False
                )
                cleanup.query(User).filter(
                    User.id.in_([teacher_a.id, teacher_b.id, student_a.id, student_b.id, admin.id])
                ).delete(synchronize_session=False)
                cleanup.commit()


def _auth(scenario, key):
    return {"Authorization": f"Bearer {scenario['tokens'][key]}"}


def _create_topic(client, scenario, owner_key, title, *, round_id=None, extra=None):
    payload = {"title": title, "slots": 2, "candidate_prefs": ["private", owner_key]}
    if round_id is not None:
        payload["round_id"] = str(round_id)
    if extra:
        payload.update(extra)
    return client.post("/api/topics", json=payload, headers=_auth(scenario, owner_key))


def test_teacher_topics_are_owner_and_current_round_scoped(client, scenario):
    created_a = _create_topic(client, scenario, "teacher_a", "A current")
    created_b = _create_topic(client, scenario, "teacher_b", "B current")
    assert created_a.status_code == created_b.status_code == 201
    with SessionLocal() as db:
        persisted_a = db.get(Topic, created_a.json()["id"])
        assert persisted_a.owner_id == scenario["teacher_a"].id
        assert persisted_a.round_id == scenario["round"].id
    with SessionLocal() as db:
        db.add(
            Topic(
                title="A old round",
                slots=1,
                owner_id=scenario["teacher_a"].id,
                round_id=scenario["old_round"].id,
                candidate_prefs=["secret-old"],
            )
        )
        db.commit()

    response = client.get("/api/topics", headers=_auth(scenario, "teacher_a"))
    assert response.status_code == 200
    body = response.json()
    assert [topic["title"] for topic in body] == ["A current"]
    assert body[0]["candidate_prefs"] == ["private", "teacher_a"]
    assert all(topic["title"] != "B current" for topic in body)

    available = client.get("/api/topics/available", headers=_auth(scenario, "student_a"))
    assert available.status_code == 200
    assert {item["title"] for item in available.json()} == {"A current", "B current"}
    assert all(set(item) == {"id", "title", "slots"} for item in available.json())


def test_topic_candidate_names_resolve_to_student_ids(client, scenario):
    candidate_names = ["Тестовый Студент Альфа", "Тестовый Студент Бета"]
    with SessionLocal() as db:
        student_a = db.get(User, scenario["student_a"].id)
        student_b = db.get(User, scenario["student_b"].id)
        assert student_a is not None
        assert student_b is not None
        student_a.full_name = "Тестовый   Студент Альфа  "
        student_b.full_name = candidate_names[1]
        db.commit()

    response = client.post(
        "/api/topics",
        json={
            "title": "Candidates by name",
            "slots": 2,
            "candidate_names": ["  тЕСТОВЫЙ   Студент Альфа ", candidate_names[1]],
        },
        headers=_auth(scenario, "teacher_a"),
    )

    assert response.status_code == 201, response.text
    body = response.json()
    expected_ids = [str(scenario["student_a"].id), str(scenario["student_b"].id)]
    assert body["candidate_prefs"] == expected_ids
    assert body["candidate_names"] == candidate_names

    with SessionLocal() as db:
        topic = db.get(Topic, body["id"])
        assert topic is not None
        assert topic.candidate_prefs == expected_ids

    own_topics = client.get("/api/topics", headers=_auth(scenario, "teacher_a"))
    assert own_topics.status_code == 200
    assert own_topics.json()[0]["candidate_names"] == candidate_names


def test_topic_candidate_names_reject_unknown_ambiguous_and_duplicate_values(client, scenario):
    duplicate_name = "Петров Иван Сергеевич"
    inactive_name = "Неактивный Студент"
    teacher_name = "Не Студент"
    with SessionLocal() as db:
        student_a = db.get(User, scenario["student_a"].id)
        student_b = db.get(User, scenario["student_b"].id)
        assert student_a is not None
        assert student_b is not None
        student_a.full_name = duplicate_name
        student_b.full_name = duplicate_name
        db.commit()
        topics_before = db.scalar(select(func.count()).select_from(Topic))

    payload = {"title": "Invalid candidate names", "slots": 1}
    ambiguous = client.post(
        "/api/topics",
        json={**payload, "candidate_names": [duplicate_name]},
        headers=_auth(scenario, "teacher_a"),
    )
    unknown = client.post(
        "/api/topics",
        json={**payload, "candidate_names": ["Несуществующий Студент"]},
        headers=_auth(scenario, "teacher_a"),
    )
    duplicate = client.post(
        "/api/topics",
        json={**payload, "candidate_names": [duplicate_name, f" {duplicate_name.lower()} "]},
        headers=_auth(scenario, "teacher_a"),
    )
    with SessionLocal() as db:
        inactive_student = db.get(User, scenario["student_a"].id)
        teacher = db.get(User, scenario["teacher_a"].id)
        assert inactive_student is not None
        assert teacher is not None
        inactive_student.full_name = inactive_name
        inactive_student.is_active = False
        teacher.full_name = teacher_name
        db.commit()

    inactive = client.post(
        "/api/topics",
        json={**payload, "candidate_names": [inactive_name]},
        headers=_auth(scenario, "teacher_a"),
    )
    non_student = client.post(
        "/api/topics",
        json={**payload, "candidate_names": [teacher_name]},
        headers=_auth(scenario, "teacher_a"),
    )
    both_fields = client.post(
        "/api/topics",
        json={
            **payload,
            "candidate_names": ["Несуществующий Студент"],
            "candidate_prefs": [str(scenario["student_a"].id)],
        },
        headers=_auth(scenario, "teacher_a"),
    )

    assert ambiguous.status_code == 422
    assert ambiguous.json()["detail"]["code"] == "candidate_ambiguous"
    assert unknown.status_code == 422
    assert unknown.json()["detail"]["code"] == "candidate_not_found"
    assert duplicate.status_code == 422
    assert inactive.status_code == 422
    assert inactive.json()["detail"]["code"] == "candidate_not_found"
    assert non_student.status_code == 422
    assert non_student.json()["detail"]["code"] == "candidate_not_found"
    assert both_fields.status_code == 422
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Topic)) == topics_before


@pytest.mark.parametrize("role_key", ["student_a", "teacher_a", "admin"])
def test_round_metadata_is_available_to_roles_in_specification(client, scenario, role_key):
    response = client.get("/api/round", headers=_auth(scenario, role_key))
    assert response.status_code == 200
    assert set(response.json()) == {"id", "deadline", "status"}


def test_topic_mass_assignment_is_rejected_without_writes(client, scenario):
    with SessionLocal() as db:
        before = db.scalar(select(func.count()).select_from(Topic))
    response = _create_topic(
        client,
        scenario,
        "teacher_a",
        "forbidden fields",
        extra={"owner_id": str(scenario["teacher_b"].id), "role": "admin", "status": "published"},
    )
    assert response.status_code == 422
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Topic)) == before


def test_student_preferences_are_private_and_reject_invalid_lists(client, scenario):
    topic = _create_topic(client, scenario, "teacher_a", "Preference target")
    assert topic.status_code == 201
    topic_id = topic.json()["id"]
    save_a = client.post("/api/me/preferences", json={"preferences": [topic_id]}, headers=_auth(scenario, "student_a"))
    save_b = client.post("/api/me/preferences", json={"preferences": []}, headers=_auth(scenario, "student_b"))
    assert save_a.status_code == save_b.status_code == 200
    assert client.get("/api/me/preferences", headers=_auth(scenario, "student_a")).json() == {"preferences": [topic_id]}
    assert client.get("/api/me/preferences", headers=_auth(scenario, "student_b")).json() == {"preferences": []}
    forged_owner = client.post(
        "/api/me/preferences",
        json={"preferences": [], "user_id": str(scenario["student_b"].id)},
        headers=_auth(scenario, "student_a"),
    )
    assert forged_owner.status_code == 422

    with SessionLocal() as db:
        first_log_count = db.scalar(select(func.count()).select_from(PreferenceChange))
    repeated = client.post(
        "/api/me/preferences", json={"preferences": [topic_id]}, headers=_auth(scenario, "student_a")
    )
    assert repeated.status_code == 200
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(PreferenceChange)) == first_log_count

    with SessionLocal() as db:
        before = (
            db.scalar(select(func.count()).select_from(StudentPreference)),
            db.scalar(select(func.count()).select_from(PreferenceChange)),
        )
    invalid = client.post(
        "/api/me/preferences", json={"preferences": [topic_id, topic_id]}, headers=_auth(scenario, "student_a")
    )
    assert invalid.status_code == 422
    with SessionLocal() as db:
        after = (
            db.scalar(select(func.count()).select_from(StudentPreference)),
            db.scalar(select(func.count()).select_from(PreferenceChange)),
        )
    assert after == before

    old_topic = Topic(
        title="Old round topic",
        slots=1,
        owner_id=scenario["teacher_a"].id,
        round_id=scenario["old_round"].id,
    )
    with SessionLocal() as db:
        db.add(old_topic)
        db.commit()
        old_topic_id = str(old_topic.id)
    cross_round = client.post(
        "/api/me/preferences", json={"preferences": [old_topic_id]}, headers=_auth(scenario, "student_a")
    )
    assert cross_round.status_code == 422

    empty = client.post("/api/me/preferences", json={"preferences": []}, headers=_auth(scenario, "student_a"))
    assert empty.status_code == 200
    assert client.get("/api/me/preferences", headers=_auth(scenario, "student_a")).json() == {"preferences": []}
    with SessionLocal() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(StudentPreference)
                .where(StudentPreference.user_id == scenario["student_a"].id)
            )
            == 0
        )


def test_preferences_reject_at_deadline_without_side_effects(client, scenario, monkeypatch):
    topic = _create_topic(client, scenario, "teacher_a", "Deadline target").json()
    saved = client.post(
        "/api/me/preferences", json={"preferences": [topic["id"]]}, headers=_auth(scenario, "student_a")
    )
    assert saved.status_code == 200
    with SessionLocal() as db:
        previous_logs = db.scalar(select(func.count()).select_from(PreferenceChange))

    fixed_now = datetime(2030, 1, 1, tzinfo=UTC)

    class FrozenDateTime:
        @classmethod
        def now(cls, tz=None):
            return fixed_now

    import app.authorization as authorization

    monkeypatch.setattr(authorization, "datetime", FrozenDateTime)
    with SessionLocal() as db:
        round_row = db.get(Round, scenario["round"].id)
        round_row.deadline = fixed_now
        db.commit()

    rejected = client.post("/api/me/preferences", json={"preferences": []}, headers=_auth(scenario, "student_a"))
    assert rejected.status_code == 409
    with SessionLocal() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(StudentPreference)
                .where(StudentPreference.user_id == scenario["student_a"].id)
            )
            == 1
        )
        assert db.scalar(select(func.count()).select_from(PreferenceChange)) == previous_logs
    assert client.get("/api/me/preferences", headers=_auth(scenario, "student_a")).status_code == 200


def test_preference_and_journal_rollback_together_on_journal_failure(client, scenario, monkeypatch):
    topic = _create_topic(client, scenario, "teacher_a", "Atomic target").json()
    monkeypatch.setattr(
        "app.routers.preferences.PreferenceChange",
        lambda **kwargs: (_ for _ in ()).throw(RuntimeError("journal failure")),
    )
    with pytest.raises(RuntimeError, match="journal failure"):
        client.post("/api/me/preferences", json={"preferences": [topic["id"]]}, headers=_auth(scenario, "student_a"))
    with SessionLocal() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(StudentPreference)
                .where(StudentPreference.user_id == scenario["student_a"].id)
            )
            == 0
        )
        assert (
            db.scalar(
                select(func.count())
                .select_from(PreferenceChange)
                .where(PreferenceChange.user_id == scenario["student_a"].id)
            )
            == 0
        )


@pytest.mark.parametrize("round_status", ["closed", "open"])
def test_closed_or_expired_round_rejects_writes_without_changes(client, scenario, monkeypatch, round_status):
    topic = _create_topic(client, scenario, "teacher_a", f"Blocked {round_status}").json()
    now = datetime(2031, 5, 1, tzinfo=UTC)

    class FrozenDateTime:
        @classmethod
        def now(cls, tz=None):
            return now

    import app.authorization as authorization

    monkeypatch.setattr(authorization, "datetime", FrozenDateTime)
    with SessionLocal() as db:
        round_row = db.get(Round, scenario["round"].id)
        round_row.status = "closed" if round_status == "closed" else "open"
        round_row.deadline = now + timedelta(hours=1) if round_status == "closed" else now - timedelta(seconds=1)
        db.commit()
    response = client.post(
        "/api/me/preferences", json={"preferences": [topic["id"]]}, headers=_auth(scenario, "student_a")
    )
    assert response.status_code == 409
    with SessionLocal() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(StudentPreference)
                .where(StudentPreference.user_id == scenario["student_a"].id)
            )
            == 0
        )
        assert (
            db.scalar(
                select(func.count())
                .select_from(PreferenceChange)
                .where(PreferenceChange.user_id == scenario["student_a"].id)
            )
            == 0
        )


def test_concurrent_replacements_leave_one_consistent_list_and_audits(client, scenario):
    topic_a = _create_topic(client, scenario, "teacher_a", "Concurrent A").json()["id"]
    topic_b = _create_topic(client, scenario, "teacher_a", "Concurrent B").json()["id"]
    barrier = __import__("threading").Barrier(2)

    def save(topic_id):
        barrier.wait(timeout=5)
        return client.post(
            "/api/me/preferences", json={"preferences": [topic_id]}, headers=_auth(scenario, "student_a")
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(save, [topic_a, topic_b]))
    assert [response.status_code for response in responses] == [200, 200]
    final = client.get("/api/me/preferences", headers=_auth(scenario, "student_a"))
    assert final.status_code == 200
    assert final.json()["preferences"] in ([topic_a], [topic_b])
    with SessionLocal() as db:
        prefs = db.scalars(select(StudentPreference).where(StudentPreference.user_id == scenario["student_a"].id)).all()
        logs = db.scalars(select(PreferenceChange).where(PreferenceChange.user_id == scenario["student_a"].id)).all()
    assert len(prefs) == 1
    assert len(logs) == 2


def test_write_reaching_round_check_after_close_is_rejected(client, scenario, monkeypatch):
    import app.routers.preferences as preferences_router

    topic = _create_topic(client, scenario, "teacher_a", "Concurrent close target").json()["id"]
    reached_round_check = Event()
    round_closed = Event()
    real_check_round_deadline = preferences_router.check_round_deadline

    def wait_for_round_close(db):
        reached_round_check.set()
        assert round_closed.wait(timeout=30)
        return real_check_round_deadline(db)

    monkeypatch.setattr(preferences_router, "check_round_deadline", wait_for_round_close)
    with SessionLocal() as closer:
        round_row = closer.get(Round, scenario["round"].id)

        def submit():
            return client.post(
                "/api/me/preferences", json={"preferences": [topic]}, headers=_auth(scenario, "student_a")
            )

        with ThreadPoolExecutor(max_workers=1) as pool:
            pending = pool.submit(submit)
            assert reached_round_check.wait(timeout=60)
            round_row.status = "closed"
            closer.commit()
            round_closed.set()
            response = pending.result(timeout=60)

    assert response.status_code == 409
    with SessionLocal() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(StudentPreference)
                .where(StudentPreference.user_id == scenario["student_a"].id)
            )
            == 0
        )
        assert (
            db.scalar(
                select(func.count())
                .select_from(PreferenceChange)
                .where(PreferenceChange.user_id == scenario["student_a"].id)
            )
            == 0
        )
