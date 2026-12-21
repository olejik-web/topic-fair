"""Роутер состояния раунда: чтение метаданных."""

import uuid
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import (
    BusinessAction,
    Round,
    RoundCreateIn,
    RoundDeadlineUpdateIn,
    RoundOut,
    User,
    get_current_user,
    get_db,
    require_permission,
)

log = structlog.get_logger()
router = APIRouter(prefix="/api/round", tags=["round"])
admin_router = APIRouter(prefix="/api/admin/rounds", tags=["admin rounds"])


@admin_router.post("", response_model=RoundOut, status_code=status.HTTP_201_CREATED)
def create_round(
    payload: RoundCreateIn,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    _perm: Annotated[
        User,
        Depends(lambda u=Depends(get_current_user): require_permission(BusinessAction.CREATE_ROUND, u)),
    ],
) -> Round:
    """Создаёт раунд (только администратор)."""
    from app.services.round_management import create_round as create_round_service

    return create_round_service(db, user, payload.deadline)


@admin_router.patch("/{round_id}", response_model=RoundOut)
def update_round_deadline(
    round_id: uuid.UUID,
    payload: RoundDeadlineUpdateIn,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    _perm: Annotated[
        User,
        Depends(lambda u=Depends(get_current_user): require_permission(BusinessAction.CREATE_ROUND, u)),
    ],
) -> Round:
    """Изменяет дедлайн раунда (только администратор)."""
    from app.services.round_management import update_round_deadline as update_service

    return update_service(db, user, round_id, payload.deadline)


@router.get("", response_model=RoundOut)
def get_round_status(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    _perm: Annotated[
        User,
        Depends(lambda u=Depends(get_current_user): require_permission(BusinessAction.GET_ROUND, u)),
    ],
) -> Round:
    """Чтение метаданных текущего раунда (student, teacher)."""
    stmt = select(Round).where(Round.is_active).limit(1)
    round_obj = db.scalar(stmt)

    if round_obj is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Текущий раунд не найден",
        )

    return round_obj
