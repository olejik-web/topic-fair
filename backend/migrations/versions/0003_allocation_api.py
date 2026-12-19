"""Подключение ядра распределения: зерно раунда и сохранённые результаты

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-19

Добавляет:
- rounds.seed: зерно жеребьёвки, фиксируется до дедлайна (ОГР-3)
- rounds.allocation_run_at: отметка о запуске распределения после дедлайна
- allocation_results: результат студента и объяснения по темам выше полученной (BR-06)
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "rounds",
        sa.Column("seed", sa.String(64), nullable=False, server_default=sa.text("gen_random_uuid()::text")),
    )
    op.add_column("rounds", sa.Column("allocation_run_at", sa.DateTime(timezone=True), nullable=True))

    op.create_table(
        "allocation_results",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("round_id", sa.Uuid(), sa.ForeignKey("rounds.id"), nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("topic_id", sa.Uuid(), sa.ForeignKey("topics.id"), nullable=True),
        sa.Column("rank_received", sa.Integer(), nullable=True),
        sa.Column("explanations", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_allocation_results_round", "allocation_results", ["round_id"])
    op.create_unique_constraint(
        "uq_allocation_results_round_user",
        "allocation_results",
        ["round_id", "user_id"],
    )
    op.execute(
        "ALTER TABLE allocation_results ADD CONSTRAINT ck_allocation_results_rank_positive "
        "CHECK (rank_received IS NULL OR rank_received > 0)"
    )


def downgrade() -> None:
    op.drop_constraint("ck_allocation_results_rank_positive", "allocation_results", type_="check")
    op.drop_constraint("uq_allocation_results_round_user", "allocation_results", type_="unique")
    op.drop_index("ix_allocation_results_round", table_name="allocation_results")
    op.drop_table("allocation_results")
    op.drop_column("rounds", "allocation_run_at")
    op.drop_column("rounds", "seed")
