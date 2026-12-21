"""Pydantic 2-схемы запросов и ответов."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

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


# --- Round schemas ---


class RoundOut(BaseModel):
    """Метаданные текущего раунда (публичные поля)."""

    id: uuid.UUID
    deadline: datetime
    status: str


class RoundCreateIn(BaseModel):
    """Параметры создания раунда администратором."""

    model_config = ConfigDict(extra="forbid")

    deadline: datetime

    @field_validator("deadline")
    @classmethod
    def deadline_must_have_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("deadline должен содержать часовой пояс")
        return value


class RoundDeadlineUpdateIn(BaseModel):
    """Новый дедлайн активного раунда."""

    model_config = ConfigDict(extra="forbid")

    deadline: datetime

    @field_validator("deadline")
    @classmethod
    def deadline_must_have_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("deadline должен содержать часовой пояс")
        return value


# --- Topic schemas ---


class TopicCreate(BaseModel):
    """Создание новой темы (только для преподавателя)."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=500)
    slots: int = Field(gt=0)
    candidate_prefs: list | None = None
    candidate_names: list[str] | None = None

    @field_validator("title")
    @classmethod
    def title_not_whitespace(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("title не может состоять только из пробелов")
        return v

    @field_validator("candidate_names")
    @classmethod
    def candidate_names_are_normalized_and_unique(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None

        names = [" ".join(name.split()) for name in value]
        if any(not name for name in names):
            raise ValueError("ФИО кандидата не может быть пустым")
        if len({name.casefold() for name in names}) != len(names):
            raise ValueError("ФИО кандидатов не должны повторяться")
        return names

    @model_validator(mode="after")
    def candidate_input_is_unambiguous(self) -> "TopicCreate":
        if self.candidate_names is not None and self.candidate_prefs is not None:
            raise ValueError("Укажите candidate_names или candidate_prefs, но не оба поля")
        return self


class TopicOut(BaseModel):
    """Тема для владельца с ID кандидатов и их отображаемыми именами."""

    id: uuid.UUID
    title: str
    slots: int
    candidate_prefs: list | None = None
    candidate_names: list[str] = Field(default_factory=list)
    created_at: datetime


class TopicAvailableOut(BaseModel):
    """Публичная информация о теме для студентов."""

    id: uuid.UUID
    title: str
    slots: int


# --- Preference schemas ---


class PreferenceList(BaseModel):
    """Список предпочтений студента: массив topic_id в порядке приоритетов."""

    model_config = ConfigDict(extra="forbid")

    preferences: list[uuid.UUID]


class PreferenceOut(BaseModel):
    """Ответ с сохранённым списком предпочтений."""

    preferences: list[uuid.UUID]


# --- Allocation result schemas ---


class ResultExplanationOut(BaseModel):
    """Почему тема списка выше полученной не досталась студенту (BR-06)."""

    topic_id: uuid.UUID
    topic_title: str
    rank_in_list: int
    slots: int
    applicants: int
    your_position: int
    last_admitted_position: int
    your_basis: str
    last_admitted_basis: str
    reason: str


class MyResultOut(BaseModel):
    """Результат студента после дедлайна: полученная тема и объяснения."""

    round_id: uuid.UUID
    status: str
    topic_id: uuid.UUID | None = None
    topic_title: str | None = None
    supervisor: str | None = None
    rank_received: int | None = None
    explanations: list[ResultExplanationOut] = Field(default_factory=list)
