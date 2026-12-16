"""Роутер состояния раунда: чтение метаданных."""

from datetime import datetime
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import BusinessAction, RoundOut, get_db, require_permission
from app.authorization import get_current_user
from app.models import Round, User

log = structlog.get_logger()
router = APIRouter(prefix="/api/round", tags=["round"])


@router.get("", response_model=RoundOut)
def get_round_status(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    _perm: Annotated[User, Depends(lambda u=Depends(get_current_user): require_permission(BusinessAction.GET_ROUND, u))],
) -> Round:
    """Чтение метаданных текущего раунда (student, teacher)."""
    stmt = select(Round).where(Round.is_active == True).limit(1)
    round_obj = db.scalar(stmt)

    if round_obj is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Текущий раунд не найден",
        )

    return round_obj
