"""Задает персональные пароли демо-студентам."""

import sqlalchemy as sa
from alembic import op
from argon2 import PasswordHasher

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

DEMO_STUDENT_PASSWORDS = [
    ("ivanov@example.com", "ivanov123"),
    ("petrova@example.com", "petrova123"),
    ("smirnov@example.com", "smirnov123"),
    ("kuznetsova@example.com", "kuznetsova123"),
    ("sokolova@example.com", "sokolova123"),
]


def upgrade() -> None:
    bind = op.get_bind()
    hasher = PasswordHasher()
    for email, password in DEMO_STUDENT_PASSWORDS:
        bind.execute(
            sa.text("UPDATE users SET password_hash = :password_hash WHERE lower(email) = lower(:email)"),
            {"email": email, "password_hash": hasher.hash(password)},
        )


def downgrade() -> None:
    bind = op.get_bind()
    hasher = PasswordHasher()
    for email, _password in DEMO_STUDENT_PASSWORDS:
        bind.execute(
            sa.text("UPDATE users SET password_hash = :password_hash WHERE lower(email) = lower(:email)"),
            {"email": email, "password_hash": hasher.hash("student123")},
        )
