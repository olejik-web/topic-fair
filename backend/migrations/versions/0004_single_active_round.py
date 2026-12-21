"""Гарантирует наличие не более одного активного раунда."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    active_count = bind.scalar(sa.text("SELECT count(*) FROM rounds WHERE is_active IS TRUE"))
    if active_count > 1:
        raise RuntimeError(
            f"Найдено {active_count} активных раундов; устраните неоднозначность вручную перед миграцией 0004."
        )
    op.create_index(
        "uq_rounds_single_active",
        "rounds",
        ["is_active"],
        unique=True,
        postgresql_where=sa.text("is_active IS TRUE"),
    )


def downgrade() -> None:
    op.drop_index("uq_rounds_single_active", table_name="rounds")
