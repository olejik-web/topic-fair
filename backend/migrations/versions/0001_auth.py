"""Пользователи и роли (студент, преподаватель, администратор раунда)

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op
from argon2 import PasswordHasher
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

user_role = postgresql.ENUM("student", "teacher", "admin", name="user_role", create_type=False)

# Демонстрационные учётные записи для синтетических данных (BRD: данные только синтетические)
DEMO_USERS = [
    {
        "id": "11111111-1111-1111-1111-111111111111",
        "email": "student@example.com",
        "password": "student123",  # nosec B105 - синтетический демо-пароль (BRD)
        "full_name": "Студент Демо",
        "role": "student",
    },
    {
        "id": "22222222-2222-2222-2222-222222222222",
        "email": "teacher@example.com",
        "password": "teacher123",  # nosec B105 - синтетический демо-пароль (BRD)
        "full_name": "Преподаватель Демо",
        "role": "teacher",
    },
    {
        "id": "33333333-3333-3333-3333-333333333333",
        "email": "admin@example.com",
        "password": "admin123",  # nosec B105 - синтетический демо-пароль (BRD)
        "full_name": "Администратор Демо",
        "role": "admin",
    },
]


def upgrade() -> None:
    bind = op.get_bind()
    user_role.create(bind, checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("role", user_role, nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    # уникальность e-mail без учёта регистра
    op.create_index("uq_users_email", "users", [sa.text("lower(email)")], unique=True)

    hasher = PasswordHasher()
    users = sa.table(
        "users",
        sa.column("id", sa.Uuid()),
        sa.column("email", sa.String),
        sa.column("password_hash", sa.String),
        sa.column("full_name", sa.String),
        sa.column("role", user_role),
    )
    op.bulk_insert(
        users,
        [
            {
                "id": user["id"],
                "email": user["email"],
                "password_hash": hasher.hash(user["password"]),
                "full_name": user["full_name"],
                "role": user["role"],
            }
            for user in DEMO_USERS
        ],
    )


def downgrade() -> None:
    op.drop_index("uq_users_email", table_name="users")
    op.drop_table("users")
    user_role.drop(op.get_bind(), checkfirst=True)
