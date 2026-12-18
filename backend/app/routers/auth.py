"""Роутер аутентификации: вход и текущий пользователь."""

from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import (
    LoginRequest,
    TokenResponse,
    User,
    UserOut,
    authenticate,
    create_access_token,
    get_current_user,
    get_db,
)

log = structlog.get_logger()
router = APIRouter(prefix="/auth", tags=["auth"])


def _to_out(user: User) -> UserOut:
    return UserOut(id=user.id, email=user.email, name=user.full_name, role=user.role)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Annotated[Session, Depends(get_db)]) -> TokenResponse:
    user = authenticate(db, payload.email, payload.password)
    if user is None:
        log.info("login_failed", email=payload.email)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверный email или пароль")

    token = create_access_token(subject=str(user.id), role=user.role.value)
    log.info("login_success", user_id=str(user.id), role=user.role.value)
    return TokenResponse(token=token, user=_to_out(user))


@router.get("/me", response_model=UserOut)
def me(user: Annotated[User, Depends(get_current_user)]) -> UserOut:
    return _to_out(user)
