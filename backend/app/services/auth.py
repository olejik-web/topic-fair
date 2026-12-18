"""Сервис аутентификации."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import User, verify_password


def authenticate(db: Session, email: str, password: str) -> User | None:
    """Возвращает пользователя при верных данных, иначе None."""
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is None or not user.is_active:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user
