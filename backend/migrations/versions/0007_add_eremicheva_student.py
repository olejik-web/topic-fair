"""Добавляет студента Еремичеву Диану Денисовну."""

import sqlalchemy as sa
from alembic import op
from argon2 import PasswordHasher
from sqlalchemy.dialects import postgresql

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

user_role = postgresql.ENUM("student", "teacher", "admin", name="user_role", create_type=False)


def upgrade() -> None:
    bind = op.get_bind()
    student_id = "99999999-9999-9999-9999-999999999999"
    email = "eremicheva@example.com"
    exists = bind.execute(
        sa.text("SELECT 1 FROM users WHERE lower(email) = lower(:email) OR id = CAST(:id AS uuid)"),
        {"email": email, "id": student_id},
    ).first()
    if exists:
        bind.execute(
            sa.text(
                "UPDATE users SET full_name = :full_name, password_hash = :password_hash, "
                "role = 'student', is_active = true "
                "WHERE lower(email) = lower(:email) OR id = CAST(:id AS uuid)"
            ),
            {
                "email": email,
                "id": student_id,
                "full_name": "Еремичева Диана Денисовна",
                "password_hash": PasswordHasher().hash("eremicheva123"),
            },
        )
        return

    users = sa.table(
        "users",
        sa.column("id", sa.Uuid()),
        sa.column("email", sa.String),
        sa.column("password_hash", sa.String),
        sa.column("full_name", sa.String),
        sa.column("role", user_role),
        sa.column("is_active", sa.Boolean),
    )
    op.bulk_insert(
        users,
        [
            {
                "id": student_id,
                "email": email,
                "password_hash": PasswordHasher().hash("eremicheva123"),
                "full_name": "Еремичева Диана Денисовна",
                "role": "student",
                "is_active": True,
            }
        ],
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text("DELETE FROM users WHERE email = 'eremicheva@example.com'"),
    )
