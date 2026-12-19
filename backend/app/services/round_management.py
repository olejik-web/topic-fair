"""Создание раундов и управление дедлайном."""

import uuid
from datetime import UTC, datetime

import structlog
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import Round, User

log = structlog.get_logger()


def create_round(db: Session, actor: User, deadline: datetime) -> Round:
    """Создаёт единственный активный раунд с серверным seed."""
    if deadline <= datetime.now(UTC):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="deadline_must_be_future")
    if db.scalar(select(Round.id).where(Round.is_active).limit(1)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="active_round_exists")

    round_obj = Round(deadline=deadline, status="open", is_active=True, seed=uuid.uuid4().hex)
    db.add(round_obj)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        original_error = getattr(exc, "orig", None)
        diagnostic = getattr(original_error, "diag", None)
        if getattr(diagnostic, "constraint_name", None) != "uq_rounds_single_active":
            raise
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="active_round_exists") from None
    db.refresh(round_obj)
    log.info("round_created", round_id=str(round_obj.id), actor_id=str(actor.id), deadline=deadline.isoformat())
    return round_obj


def update_round_deadline(db: Session, actor: User, round_id: uuid.UUID, deadline: datetime) -> Round:
    """Изменяет дедлайн открытого активного раунда под блокировкой строки."""
    round_obj = db.scalar(select(Round).where(Round.id == round_id).with_for_update())
    if round_obj is None or not round_obj.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="round_not_found")
    if round_obj.allocation_run_at is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="round_already_allocated")
    now = datetime.now(UTC)
    if round_obj.status != "open" or round_obj.deadline <= now:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="round_closed")

    round_obj.deadline = deadline
    if deadline <= now:
        round_obj.status = "closed"
    db.commit()
    db.refresh(round_obj)
    log.info(
        "round_deadline_updated",
        round_id=str(round_obj.id),
        actor_id=str(actor.id),
        deadline=deadline.isoformat(),
    )
    return round_obj
