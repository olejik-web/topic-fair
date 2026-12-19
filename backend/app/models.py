"""Модели данных. Схема меняется только миграцией Alembic."""

import enum
import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy import Boolean, DateTime, Enum, String
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class UserRole(enum.StrEnum):
    """Роли из BRD: студент, преподаватель, администратор раунда."""

    student = "student"
    teacher = "teacher"
    admin = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=sa.text("gen_random_uuid()")
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole, name="user_role"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=sa.true())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )


class Round(Base):
    """Текущий раунд с дедлайном и статусом."""

    __tablename__ = "rounds"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=sa.text("gen_random_uuid()")
    )
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open", server_default="open")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=sa.true())
    seed: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default=lambda: uuid.uuid4().hex,
        server_default=sa.text("gen_random_uuid()::text"),
    )
    allocation_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )

    __table_args__ = (
        sa.Index("ix_rounds_active", "is_active"),
        sa.Index(
            "uq_rounds_single_active",
            "is_active",
            unique=True,
            postgresql_where=sa.text("is_active IS TRUE"),
        ),
    )


class Topic(Base):
    """Тема курсовой/электива, опубликованная преподавателем."""

    __tablename__ = "topics"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=sa.text("gen_random_uuid()")
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    slots: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    owner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False)
    round_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), sa.ForeignKey("rounds.id"), nullable=False)
    candidate_prefs: Mapped[list | None] = mapped_column(postgresql.JSONB, nullable=True, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )

    __table_args__ = (
        sa.Index("ix_topics_owner", "owner_id"),
        sa.Index("ix_topics_round", "round_id"),
        sa.CheckConstraint("slots > 0", name="ck_topics_slots_positive"),
    )


class StudentPreference(Base):
    """Список предпочтений студента для конкретного раунда."""

    __tablename__ = "student_preferences"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=sa.text("gen_random_uuid()")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False)
    round_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), sa.ForeignKey("rounds.id"), nullable=False)
    topic_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), sa.ForeignKey("topics.id"), nullable=False)
    rank: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )

    __table_args__ = (
        sa.Index("ix_student_prefs_user", "user_id", "round_id"),
        sa.UniqueConstraint("user_id", "round_id", "rank", name="uq_student_prefs_user_round_rank"),
        sa.UniqueConstraint("user_id", "round_id", "topic_id", name="uq_student_prefs_user_round_topic"),
        sa.CheckConstraint("rank > 0", name="ck_student_prefs_rank_positive"),
    )


class PreferenceChange(Base):
    """Минимальный журнал изменений предпочтений студента."""

    __tablename__ = "preference_changes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=sa.text("gen_random_uuid()")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False)
    round_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), sa.ForeignKey("rounds.id"), nullable=False)
    old_snapshot: Mapped[list | None] = mapped_column(postgresql.JSONB, nullable=True, default=None)
    new_snapshot: Mapped[list | None] = mapped_column(postgresql.JSONB, nullable=True, default=None)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )

    __table_args__ = (sa.Index("ix_pref_changes_user", "user_id", "round_id"),)


class AllocationResult(Base):
    """Сохранённый результат распределения: тема студента и объяснения (BR-06)."""

    __tablename__ = "allocation_results"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=sa.text("gen_random_uuid()")
    )
    round_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), sa.ForeignKey("rounds.id"), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False)
    topic_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), sa.ForeignKey("topics.id"), nullable=True, default=None
    )
    rank_received: Mapped[int | None] = mapped_column(sa.Integer, nullable=True, default=None)
    explanations: Mapped[list] = mapped_column(
        postgresql.JSONB, nullable=False, default=list, server_default=sa.text("'[]'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
    )

    __table_args__ = (
        sa.Index("ix_allocation_results_round", "round_id"),
        sa.UniqueConstraint("round_id", "user_id", name="uq_allocation_results_round_user"),
        sa.CheckConstraint("rank_received IS NULL OR rank_received > 0", name="ck_allocation_results_rank_positive"),
    )
