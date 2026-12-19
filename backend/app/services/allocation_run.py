"""Запуск распределения раунда и чтение результата студента (ALLOCATION-API-01).

Ядро распределения (:mod:`app.services.allocation`) не зависит от БД. Этот модуль готовит вход
из таблиц ``topics`` и ``student_preferences``, запускает расчёт после дедлайна и сохраняет
снимок результата в ``allocation_results``.

Расчёт идемпотентен: отметка ``rounds.allocation_run_at`` и блокировка строки раунда гарантируют,
что раунд распределяется ровно один раз, сколько бы запросов ни пришло одновременно.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import structlog
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import AllocationResult, MyResultOut, ResultExplanationOut, Round, StudentPreference, Topic, User
from app.services.allocation import PriorityBasis, TopicExplanation, TopicInput, allocate

log = structlog.get_logger()

_BASIS_LABEL = {
    PriorityBasis.TEACHER: "предпочтение преподавателя",
    PriorityBasis.LOTTERY: "жеребьёвка",
}


def _plural(number: int, one: str, few: str, many: str) -> str:
    """Русское склонение существительного после числа."""
    tail, hundreds = number % 10, number % 100
    if tail == 1 and hundreds != 11:
        return one
    if 2 <= tail <= 4 and not 12 <= hundreds <= 14:
        return few
    return many


def _occupied(slots: int) -> str:
    """«1 место занято», «2 места заняты», «5 мест заняты»."""
    word = _plural(slots, "место", "места", "мест")
    verb = "занято" if slots % 10 == 1 and slots % 100 != 11 else "заняты"
    return f"{slots} {word} {verb}"


def _reason(explanation: TopicExplanation) -> str:
    """Текст объяснения для интерфейса: квота, ваше место и основание приоритета (BR-06)."""
    your_basis = _BASIS_LABEL[explanation.your_basis]
    last_basis = _BASIS_LABEL[explanation.last_admitted_basis]
    return (
        f"{_occupied(explanation.slots).capitalize()} студентами, которые стоят выше вас в очереди темы. "
        f"Ваше место — {explanation.your_position} из {explanation.applicants} (основание: {your_basis}), "
        f"последнее принятое место — {explanation.last_admitted_position} (основание: {last_basis})."
    )


def _candidate_prefs(value: list | None) -> tuple[str, ...]:
    """Кандидаты преподавателя из JSONB: только непустые строки, порядок сохраняется."""
    if not value:
        return ()
    return tuple(item for item in value if isinstance(item, str) and item)


def _build_inputs(db: Session, round_id: uuid.UUID) -> tuple[dict[str, list[str]], list[TopicInput]]:
    """Готовит вход ядра: списки тем студентов по рангам и темы с квотами и кандидатами."""
    topics = list(db.scalars(select(Topic).where(Topic.round_id == round_id).order_by(Topic.created_at, Topic.id)))
    topic_inputs = [
        TopicInput(id=str(topic.id), slots=topic.slots, candidate_prefs=_candidate_prefs(topic.candidate_prefs))
        for topic in topics
    ]

    rows = db.execute(
        select(StudentPreference.user_id, StudentPreference.topic_id)
        .where(StudentPreference.round_id == round_id)
        .order_by(StudentPreference.user_id, StudentPreference.rank)
    ).all()
    students: dict[str, list[str]] = {}
    for user_id, topic_id in rows:
        students.setdefault(str(user_id), []).append(str(topic_id))
    return students, topic_inputs


def ensure_round_allocation(db: Session, round_obj: Round) -> int:
    """Считает распределение раунда после дедлайна и сохраняет результаты, если ещё не считал.

    Возвращает число сохранённых результатов (0 — распределение уже было построено).
    """
    locked = db.scalar(select(Round).where(Round.id == round_obj.id).with_for_update())
    if locked is None:
        raise LookupError("раунд не найден")
    if locked.allocation_run_at is not None:
        db.rollback()
        return 0

    students, topic_inputs = _build_inputs(db, locked.id)
    allocation = allocate(students, topic_inputs, locked.seed)
    now = datetime.now(UTC)
    results = []
    for student in students:
        explained = allocation.explain(student)
        results.append(
            AllocationResult(
                round_id=locked.id,
                user_id=uuid.UUID(student),
                topic_id=uuid.UUID(explained.topic_id) if explained.topic_id is not None else None,
                rank_received=explained.rank_received,
                explanations=[
                    {
                        "topic_id": str(item.topic_id),
                        "rank_in_list": item.rank_in_list,
                        "slots": item.slots,
                        "applicants": item.applicants,
                        "your_position": item.your_position,
                        "last_admitted_position": item.last_admitted_position,
                        "your_basis": item.your_basis.value,
                        "last_admitted_basis": item.last_admitted_basis.value,
                    }
                    for item in explained.explanations
                ],
                created_at=now,
            )
        )

    db.add_all(results)
    locked.allocation_run_at = now
    db.commit()
    log.info(
        "allocation_completed",
        round_id=str(locked.id),
        students=len(students),
        topics=len(topic_inputs),
        assigned=sum(1 for item in results if item.topic_id is not None),
    )
    return len(results)


def get_student_result(db: Session, round_obj: Round, user_id: uuid.UUID) -> MyResultOut | None:
    """Сохранённый результат студента; ``None`` — студент не участвовал в раунде."""
    row = db.scalar(
        select(AllocationResult).where(
            AllocationResult.round_id == round_obj.id,
            AllocationResult.user_id == user_id,
        )
    )
    if row is None:
        return None

    topic_title = supervisor = None
    if row.topic_id is not None:
        topic_row = db.execute(
            select(Topic.title, User.full_name)
            .join(User, Topic.owner_id == User.id)
            .where(Topic.id == row.topic_id)
        ).first()
        if topic_row is not None:
            topic_title, supervisor = topic_row

    titles = {
        topic_id: title
        for topic_id, title in db.execute(
            select(Topic.id, Topic.title).where(Topic.round_id == round_obj.id)
        ).all()
    }

    explanations = []
    for item in row.explanations:
        topic_id = uuid.UUID(item["topic_id"])
        explanation = TopicExplanation(
            topic_id=item["topic_id"],
            rank_in_list=item["rank_in_list"],
            slots=item["slots"],
            applicants=item["applicants"],
            your_position=item["your_position"],
            last_admitted_position=item["last_admitted_position"],
            your_basis=PriorityBasis(item["your_basis"]),
            last_admitted_basis=PriorityBasis(item["last_admitted_basis"]),
        )
        explanations.append(
            ResultExplanationOut(
                topic_id=topic_id,
                topic_title=titles.get(topic_id, ""),
                rank_in_list=explanation.rank_in_list,
                slots=explanation.slots,
                applicants=explanation.applicants,
                your_position=explanation.your_position,
                last_admitted_position=explanation.last_admitted_position,
                your_basis=explanation.your_basis.value,
                last_admitted_basis=explanation.last_admitted_basis.value,
                reason=_reason(explanation),
            )
        )

    return MyResultOut(
        round_id=round_obj.id,
        status="assigned" if row.topic_id is not None else "unassigned",
        topic_id=row.topic_id,
        topic_title=topic_title,
        supervisor=supervisor,
        rank_received=row.rank_received,
        explanations=explanations,
    )
