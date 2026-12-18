"""Добавление таблиц round, topics, student_preferences, preference_changes

Revision ID: 0002_round_topic_preferences
Revises: 0001
Create Date: 2026-12-16

Добавляет:
- rounds: текущий раунд с дедлайном и статусом
- topics: темы курсовых/элективов с квотами и владельцем
- student_preferences: список предпочтений студента (ранжированный)
- preference_changes: журнал изменений предпочтений
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Таблица раундов
    op.create_table(
        "rounds",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("deadline", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="open"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_rounds_active", "rounds", ["is_active"])

    # Таблица тем
    op.create_table(
        "topics",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("slots", sa.Integer(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("round_id", sa.Uuid(), sa.ForeignKey("rounds.id"), nullable=False),
        sa.Column("candidate_prefs", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_topics_owner", "topics", ["owner_id"])
    op.create_index("ix_topics_round", "topics", ["round_id"])
    op.execute("ALTER TABLE topics ADD CONSTRAINT ck_topics_slots_positive CHECK (slots > 0)")

    # Таблица предпочтений студента
    op.create_table(
        "student_preferences",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("round_id", sa.Uuid(), sa.ForeignKey("rounds.id"), nullable=False),
        sa.Column("topic_id", sa.Uuid(), sa.ForeignKey("topics.id"), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_student_prefs_user", "student_preferences", ["user_id", "round_id"])
    op.create_unique_constraint(
        "uq_student_prefs_user_round_rank",
        "student_preferences",
        ["user_id", "round_id", "rank"],
    )
    op.create_unique_constraint(
        "uq_student_prefs_user_round_topic",
        "student_preferences",
        ["user_id", "round_id", "topic_id"],
    )
    op.execute("ALTER TABLE student_preferences ADD CONSTRAINT ck_student_prefs_rank_positive CHECK (rank > 0)")

    # Таблица журнала изменений
    op.create_table(
        "preference_changes",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("round_id", sa.Uuid(), sa.ForeignKey("rounds.id"), nullable=False),
        sa.Column("old_snapshot", postgresql.JSONB(), nullable=True),
        sa.Column("new_snapshot", postgresql.JSONB(), nullable=True),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_pref_changes_user", "preference_changes", ["user_id", "round_id"])


def downgrade() -> None:
    op.drop_index("ix_pref_changes_user", table_name="preference_changes")
    op.drop_table("preference_changes")
    op.drop_constraint("uq_student_prefs_user_round_topic", "student_preferences", type_="unique")
    op.drop_constraint("uq_student_prefs_user_round_rank", "student_preferences", type_="unique")
    op.drop_index("ix_student_prefs_user", table_name="student_preferences")
    op.drop_constraint("ck_student_prefs_rank_positive", "student_preferences", type_="check")
    op.drop_table("student_preferences")
    op.drop_constraint("ck_topics_slots_positive", "topics", type_="check")
    op.drop_index("ix_topics_round", table_name="topics")
    op.drop_index("ix_topics_owner", table_name="topics")
    op.drop_table("topics")
    op.drop_index("ix_rounds_active", table_name="rounds")
    op.drop_table("rounds")
