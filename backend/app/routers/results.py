"""Роутер результата студента: полученная тема и объяснения (BR-06, UC-03)."""

from datetime import UTC, datetime
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import (
    BusinessAction,
    MyResultOut,
    Round,
    User,
    ensure_round_allocation,
    get_current_user,
    get_db,
    get_student_result,
    require_permission,
)

log = structlog.get_logger()
router = APIRouter(prefix="/api/me", tags=["result"])


@router.get("/result", response_model=MyResultOut)
def get_my_result(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    _perm: Annotated[
        User,
        Depends(lambda u=Depends(get_current_user): require_permission(BusinessAction.GET_MY_RESULT, u)),
    ],
) -> MyResultOut:
    """Результат студента после дедлайна: тема и почему не достались темы выше неё."""
    round_obj = db.scalar(select(Round).where(Round.is_active).limit(1))
    if round_obj is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "no_round", "message": "Текущий раунд не найден"},
        )

    if datetime.now(UTC) < round_obj.deadline:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "deadline_not_reached",
                "message": "Дедлайн не наступил: результат появится после его окончания",
            },
        )

    ensure_round_allocation(db, round_obj)
    result = get_student_result(db, round_obj, user.id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "no_participation",
                "message": "Вы не участвовали в распределении: список тем не сохранён",
            },
        )

    log.info("student_result_read", user_id=str(user.id), status=result.status)
    return result
