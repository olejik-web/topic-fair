"""Роутер предпочтений студента: чтение и запись собственного списка."""

import uuid
from datetime import datetime
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import BusinessAction, PreferenceList, PreferenceOut, get_db, require_permission
from app.authorization import check_round_deadline, get_current_user
from app.models import Round, StudentPreference, Topic, User

log = structlog.get_logger()
router = APIRouter(prefix="/api/me/preferences", tags=["preferences"])


@router.get("", response_model=PreferenceOut)
def get_my_preferences(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    _perm: Annotated[User, Depends(lambda u=Depends(get_current_user): require_permission(BusinessAction.GET_MYPREFERENCES, u))],
) -> PreferenceOut:
    """Чтение собственного списка предпочтений (только студент)."""
    # Получаем текущий активный раунд
    stmt_round = select(Round).where(Round.is_active == True).limit(1)
    round_obj = db.scalar(stmt_round)
    if round_obj is None:
        return PreferenceOut(preferences=[])

    # Получаем предпочтения студента для текущего раунда
    stmt = (
        select(StudentPreference)
        .where(
            StudentPreference.user_id == user.id,
            StudentPreference.round_id == round_obj.id,
        )
        .order_by(StudentPreference.rank)
    )
    prefs = list(db.scalars(stmt).all())

    # Возвращаем только topic_id в порядке рангов
    topic_ids = [str(p.topic_id) for p in prefs]
    # Преобразуем обратно в UUID для консистентности
    topic_ids_uuid = [uuid.UUID(tid) for tid in topic_ids]

    return PreferenceOut(preferences=topic_ids_uuid)


@router.post("", response_model=PreferenceOut)
def post_my_preferences(
    payload: PreferenceList,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    _perm: Annotated[User, Depends(lambda u=Depends(get_current_user): require_permission(BusinessAction.POST_MYPREFERENCES, u))],
) -> PreferenceOut:
    """Запись собственного списка предпочтений (только студент, до дедлайна)."""
    # Проверка дедлайна
    check_round_deadline(db)

    # Получаем текущий активный раунд
    stmt_round = select(Round).where(Round.is_active == True).limit(1)
    round_obj = db.scalar(stmt_round)
    if round_obj is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Текущий раунд не найден",
        )

    # Валидация: все topic_id должны существовать и быть в текущем раунде
    topic_ids = payload.preferences
    if not topic_ids:
        # Пустой список допустим
        # Удаляем старые предпочтения если есть
        stmt_del = (
            select(StudentPreference)
            .where(
                StudentPreference.user_id == user.id,
                StudentPreference.round_id == round_obj.id,
            )
        )
        db.execute(stmt_del)
        db.commit()
        return PreferenceOut(preferences=[])

    # Проверяем уникальность (повтор темы — ошибка)
    if len(topic_ids) != len(set(topic_ids)):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Тема не может быть указана более одного раза",
        )

    # Получаем все существующие темы текущего раунда
    stmt_topics = select(Topic).where(Topic.round_id == round_obj.id)
    existing_topics = {str(t.id): t for t in db.scalars(stmt_topics).all()}

    # Проверяем каждый topic_id
    for i, tid in enumerate(topic_ids):
        tid_str = str(tid)
        if tid_str not in existing_topics:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Тема {tid_str} не найдена или не относится к текущему раунду",
            )

    # Атомарная замена списка: удаляем старые, добавляем новые
    # Сначала получаем старый снимок
    stmt_old = (
        select(StudentPreference)
        .where(
            StudentPreference.user_id == user.id,
            StudentPreference.round_id == round_obj.id,
        )
        .order_by(StudentPreference.rank)
    )
    old_prefs = list(db.scalars(stmt_old).all())
    old_snapshot = [str(p.topic_id) for p in old_prefs]

    # Удаляем старые предпочтения
    stmt_del = (
        select(StudentPreference)
        .where(
            StudentPreference.user_id == user.id,
            StudentPreference.round_id == round_obj.id,
        )
    )
    db.execute(stmt_del)

    # Добавляем новые
    now = datetime.now().astimezone()
    new_prefs = [
        StudentPreference(
            user_id=user.id,
            round_id=round_obj.id,
            topic_id=tid,
            rank=i + 1,
            updated_at=now,
        )
        for i, tid in enumerate(topic_ids)
    ]
    db.add_all(new_prefs)

    # Проверяем, было ли фактическое изменение
    new_snapshot = [str(p.topic_id) for p in new_prefs]
    has_change = (old_snapshot != new_snapshot)

    db.commit()

    # Запись в журнал (только при фактическом изменении)
    if has_change:
        from app.models import PreferenceChange

        change = PreferenceChange(
            user_id=user.id,
            round_id=round_obj.id,
            old_snapshot=old_snapshot,
            new_snapshot=new_snapshot,
            changed_at=now,
        )
        db.add(change)
        db.commit()

    log.info("preferences_updated", user_id=str(user.id), count=len(topic_ids))

    return PreferenceOut(preferences=topic_ids)
