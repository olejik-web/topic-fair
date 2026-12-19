"""Централизованная политика разрешённых бизнес-действий.

Модуль определяет все допустимые действия и соответствующие им роли.
Неизвестные действия или роли автоматически запрещают доступ.
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import Annotated

import structlog
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import get_db
from .deps import _UNAUTHORIZED, get_current_user
from .models import User, UserRole
from .security import decode_token

_bearer = HTTPBearer(auto_error=False)
log = structlog.get_logger()


class BusinessAction(enum.StrEnum):
    """Перечисление бизнес-действий, покрывающее матрицу RBAC-01."""

    GET_ROUND = "get_round"
    CREATE_TOPIC = "create_topic"
    READ_OWN_TOPICS = "read_own_topics"
    READ_AVAILABLE_TOPICS = "read_available_topics"
    GET_MYPREFERENCES = "get_my_preferences"
    POST_MYPREFERENCES = "post_my_preferences"
    GET_MY_RESULT = "get_my_result"
    CREATE_ROUND = "create_round"


# Единый mapping action -> allowed roles.
# Если действие отсутствует — доступ запрещён (по умолчанию).
_POLICY: dict[BusinessAction, frozenset[UserRole]] = {
    BusinessAction.GET_ROUND: frozenset({UserRole.student, UserRole.teacher, UserRole.admin}),
    BusinessAction.CREATE_TOPIC: frozenset({UserRole.teacher}),
    BusinessAction.READ_OWN_TOPICS: frozenset({UserRole.teacher}),
    BusinessAction.READ_AVAILABLE_TOPICS: frozenset({UserRole.student}),
    BusinessAction.GET_MYPREFERENCES: frozenset({UserRole.student}),
    BusinessAction.POST_MYPREFERENCES: frozenset({UserRole.student}),
    BusinessAction.GET_MY_RESULT: frozenset({UserRole.student}),
    BusinessAction.CREATE_ROUND: frozenset({UserRole.admin}),
}


def require_permission(action: BusinessAction, user: Annotated[User, Depends(get_current_user)]) -> User:
    """Зависимость FastAPI: проверяет, разрешено ли действие текущей роли.

    - Неизвестное действие -> 500 (ошибка конфигурации, обнаруживается при сборке).
    - Роль пользователя не в списке -> 403.
    """
    allowed = _POLICY.get(action)
    if allowed is None:
        # Неизвестное действие — ошибка конфигурации, а не пользователя.
        log.error("rbac_unknown_action", action=action.value)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Неизвестное бизнес-действие",
        )
    if user.role not in allowed:
        log.info("rbac_forbidden", user_id=str(user.id), user_role=user.role.value, action=action.value)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав",
        )
    return user


def validate_jwt_token(token: str) -> dict:
    """Валидирует JWT и возвращает payload.

    Корректно обрабатывает все виды некорректных токенов без 500:
    - невалидная подпись
    - истёкший срок
    - отсутствующие sub/exp
    - некорректные типы claims
    """
    try:
        payload = decode_token(token)
    except Exception:  # noqa: BLE001 — любой сбой декодирования -> 401
        raise _UNAUTHORIZED from None

    # Проверяем обязательные claims
    if "sub" not in payload:
        raise _UNAUTHORIZED
    if "exp" not in payload:
        raise _UNAUTHORIZED

    # sub должен быть строкой (UUID)
    if not isinstance(payload["sub"], str):
        raise _UNAUTHORIZED

    return payload


def check_round_deadline(db: Session, current_time: datetime | None = None) -> None:
    """Проверяет, не наступил ли дедлайн текущего раунда.

    Raises:
        HTTPException: 409 Conflict, если дедлайн наступил или раунд закрыт.
    """
    from .models import Round

    if current_time is None:
        current_time = datetime.now().astimezone()

    # Получаем текущий активный раунд
    stmt = (
        select(Round)
        .where(Round.is_active == True)  # noqa: E712
        .limit(1)
        .with_for_update()
    )
    round_obj = db.scalar(stmt)

    if round_obj is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Текущий раунд не найден",
        )

    if round_obj.status != "open":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Приём тем завершён",
        )

    if current_time >= round_obj.deadline:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Дедлайн наступил",
        )


def check_ownership(user: User, resource_owner_id: uuid.UUID) -> bool:
    """Проверяет, что пользователь является владельцем ресурса."""
    return user.id == resource_owner_id


def get_current_user_from_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Загружает пользователя из токена, валидируя JWT.

    Аналогично get_current_user, но с улучшенной обработкой ошибок JWT.
    """
    if credentials is None:
        raise _UNAUTHORIZED
    try:
        payload = validate_jwt_token(credentials.credentials)
        user_id = uuid.UUID(payload["sub"])
    except HTTPException:
        raise
    except Exception:  # noqa: BLE001
        raise _UNAUTHORIZED from None

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise _UNAUTHORIZED
    return user
