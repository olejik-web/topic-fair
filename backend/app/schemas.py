"""Pydantic 2-схемы запросов и ответов."""

import uuid

from pydantic import BaseModel, EmailStr, Field

from .models import UserRole


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class UserOut(BaseModel):
    """Профиль пользователя. Поле name совпадает с контрактом фронтенда."""

    id: uuid.UUID
    email: EmailStr
    name: str
    role: UserRole


class TokenResponse(BaseModel):
    token: str
    token_type: str = "bearer"
    user: UserOut
