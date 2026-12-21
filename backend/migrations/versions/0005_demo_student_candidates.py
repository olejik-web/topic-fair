"""Добавляет демо-студентов для ручной проверки предпочтений по ФИО."""

import sqlalchemy as sa
from alembic import op
from argon2 import PasswordHasher
from sqlalchemy.dialects import postgresql

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

user_role = postgresql.ENUM("student", "teacher", "admin", name="user_role", create_type=False)

DEMO_STUDENTS = [
    {
        "id": "44444444-4444-4444-4444-444444444444",
        "email": "ivanov@example.com",
        "full_name": "Иванов Иван Иванович",
        "password": "ivanov123",  # nosec B105 - синтетический демо-пароль
    },
    {
        "id": "55555555-5555-5555-5555-555555555555",
        "email": "petrova@example.com",
        "full_name": "Петрова Анна Сергеевна",
        "password": "petrova123",  # nosec B105 - синтетический демо-пароль
    },
    {
        "id": "66666666-6666-6666-6666-666666666666",
        "email": "smirnov@example.com",
        "full_name": "Смирнов Алексей Павлович",
        "password": "smirnov123",  # nosec B105 - синтетический демо-пароль
    },
    {
        "id": "77777777-7777-7777-7777-777777777777",
        "email": "kuznetsova@example.com",
        "full_name": "Кузнецова Мария Дмитриевна",
        "password": "kuznetsova123",  # nosec B105 - синтетический демо-пароль
    },
    {
        "id": "88888888-8888-8888-8888-888888888888",
        "email": "sokolova@example.com",
        "full_name": "Соколова Елена Олеговна",
        "password": "sokolova123",  # nosec B105 - синтетический демо-пароль
    },
]


def upgrade() -> None:
    bind = op.get_bind()
    hasher = PasswordHasher()
    users = sa.table(
        "users",
        sa.column("id", sa.Uuid()),
        sa.column("email", sa.String),
        sa.column("password_hash", sa.String),
        sa.column("full_name", sa.String),
        sa.column("role", user_role),
        sa.column("is_active", sa.Boolean),
    )

    for student in DEMO_STUDENTS:
        exists = bind.execute(
            sa.text("SELECT 1 FROM users WHERE lower(email) = lower(:email) OR id = CAST(:id AS uuid)"),
            {"email": student["email"], "id": student["id"]},
        ).first()
        if exists:
            continue

        op.bulk_insert(
            users,
            [
                {
                    "id": student["id"],
                    "email": student["email"],
                    "password_hash": hasher.hash(student["password"]),
                    "full_name": student["full_name"],
                    "role": "student",
                    "is_active": True,
                }
            ],
        )


def downgrade() -> None:
    bind = op.get_bind()
    for student in DEMO_STUDENTS:
        bind.execute(
            sa.text("DELETE FROM users WHERE id = CAST(:id AS uuid)"),
            {"id": student["id"]},
        )
