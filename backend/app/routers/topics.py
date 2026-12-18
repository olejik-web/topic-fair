"""Роутер управления темами: публикация и чтение."""

import uuid
from datetime import datetime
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
    check_round_deadline,
    get_current_user,
    get_db,
    require_permission,
)

log = structlog.get_logger()
router = APIRouter(prefix="/api/topics", tags=["topics"])


@router.post("", response_model=TopicOut, status_code=status.HTTP_201_CREATED)
def create_topic(
    payload: TopicCreate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    _perm: Annotated[User, Depends(lambda u=Depends(get_current_user): require_permission(BusinessAction.CREATE_TOPIC, u))],
) -> Topic:
    """Публикация новой темы (только преподаватель, до дедлайна)."""
    # Проверка дедлайна
    check_round_deadline(db)

    # Получаем текущий активный раунд
    stmt = select(Round).where(Round.is_active == True).limit(1)  # noqa: E712
    round_obj = db.scalar(stmt)
    if round_obj is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Текущий раунд не найден",
        )

    # Создаём тему — owner_id и round_id определяются сервером
    topic = Topic(
        title=payload.title,
        slots=payload.slots,
        owner_id=user.id,
        round_id=round_obj.id,
        candidate_prefs=payload.candidate_prefs,
    )
    db.add(topic)
    db.commit()
    db.refresh(topic)

    log.info("topic_created", topic_id=str(topic.id), owner_id=str(user.id))
    return topic


@router.get("", response_model=list[TopicOut])
def get_own_topics(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    _perm: Annotated[User, Depends(lambda u=Depends(get_current_user): require_permission(BusinessAction.READ_OWN_TOPICS, u))],
) -> list[Topic]:
    """Чтение собственных тем преподавателя."""
    current_round = db.scalar(select(Round).where(Round.is_active == True).limit(1))  # noqa: E712
    if current_round is None:
        return []
    stmt = (
        select(Topic)
        .where(Topic.owner_id == user.id, Topic.round_id == current_round.id)
        .order_by(Topic.created_at)
    )
    return list(db.scalars(stmt).all())


@router.get("/available", response_model=list[TopicAvailableOut])
def get_available_topics(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    _perm: Annotated[User, Depends(lambda u=Depends(get_current_user): require_permission(BusinessAction.READ_AVAILABLE_TOPICS, u))],
) -> list[Topic]:
    """Публичные поля опубликованных тем текущего раунда (для студентов)."""
    # Получаем текущий активный раунд
    stmt_round = select(Round).where(Round.is_active == True).limit(1)
    round_obj = db.scalar(stmt_round)
    if round_obj is None:
        return []

    stmt = (
        select(Topic)
        .where(Topic.round_id == round_obj.id)
        .order_by(Topic.created_at)
    )
    return list(db.scalars(stmt).all())
