"""Роутер управления темами: публикация и чтение."""

import uuid
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import (
    BusinessAction,
    Round,
    Topic,
    TopicAvailableOut,
    TopicCreate,
    TopicOut,
    User,
    UserRole,
    check_round_deadline,
    get_current_user,
    get_db,
    require_permission,
)
from app.services.candidate_resolution import CandidateNameResolutionError, resolve_candidate_names

log = structlog.get_logger()
router = APIRouter(prefix="/api/topics", tags=["topics"])


def _topic_outputs(db: Session, topics: list[Topic]) -> list[TopicOut]:
    candidate_ids: set[uuid.UUID] = set()
    for topic in topics:
        for candidate_id in topic.candidate_prefs or []:
            try:
                candidate_ids.add(uuid.UUID(str(candidate_id)))
            except (TypeError, ValueError):
                continue

    students_by_id = {}
    if candidate_ids:
        students = db.scalars(select(User).where(User.id.in_(candidate_ids), User.role == UserRole.student)).all()
        students_by_id = {str(student.id): " ".join(student.full_name.split()) for student in students}

    return [
        TopicOut(
            id=topic.id,
            title=topic.title,
            slots=topic.slots,
            candidate_prefs=topic.candidate_prefs,
            candidate_names=[
                students_by_id[str(candidate_id)]
                for candidate_id in topic.candidate_prefs or []
                if str(candidate_id) in students_by_id
            ],
            created_at=topic.created_at,
        )
        for topic in topics
    ]


@router.post("", response_model=TopicOut, status_code=status.HTTP_201_CREATED)
def create_topic(
    payload: TopicCreate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    _perm: Annotated[
        User,
        Depends(lambda u=Depends(get_current_user): require_permission(BusinessAction.CREATE_TOPIC, u)),
    ],
) -> TopicOut:
    """Публикация новой темы (только преподаватель, до дедлайна)."""
    # Проверка дедлайна
    check_round_deadline(db)

    # Получаем текущий активный раунд
    stmt = select(Round).where(Round.is_active).limit(1)
    round_obj = db.scalar(stmt)
    if round_obj is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Текущий раунд не найден",
        )

    # Создаём тему — owner_id и round_id определяются сервером
    candidate_prefs = payload.candidate_prefs
    if payload.candidate_names is not None:
        try:
            candidates = resolve_candidate_names(db, payload.candidate_names)
        except CandidateNameResolutionError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"code": exc.code},
            ) from exc
        candidate_prefs = [str(candidate.id) for candidate in candidates] or None

    topic = Topic(
        title=payload.title,
        slots=payload.slots,
        owner_id=user.id,
        round_id=round_obj.id,
        candidate_prefs=candidate_prefs,
    )
    db.add(topic)
    db.commit()
    db.refresh(topic)

    log.info("topic_created", topic_id=str(topic.id), owner_id=str(user.id))
    return _topic_outputs(db, [topic])[0]


@router.get("", response_model=list[TopicOut])
def get_own_topics(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    _perm: Annotated[
        User,
        Depends(lambda u=Depends(get_current_user): require_permission(BusinessAction.READ_OWN_TOPICS, u)),
    ],
) -> list[TopicOut]:
    """Чтение собственных тем преподавателя."""
    current_round = db.scalar(select(Round).where(Round.is_active).limit(1))
    if current_round is None:
        return []
    stmt = select(Topic).where(Topic.owner_id == user.id, Topic.round_id == current_round.id).order_by(Topic.created_at)
    return _topic_outputs(db, list(db.scalars(stmt).all()))


@router.get("/available", response_model=list[TopicAvailableOut])
def get_available_topics(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    _perm: Annotated[
        User,
        Depends(lambda u=Depends(get_current_user): require_permission(BusinessAction.READ_AVAILABLE_TOPICS, u)),
    ],
) -> list[Topic]:
    """Публичные поля опубликованных тем текущего раунда (для студентов)."""
    # Получаем текущий активный раунд
    stmt_round = select(Round).where(Round.is_active).limit(1)
    round_obj = db.scalar(stmt_round)
    if round_obj is None:
        return []

    stmt = select(Topic).where(Topic.round_id == round_obj.id).order_by(Topic.created_at)
    return list(db.scalars(stmt).all())
