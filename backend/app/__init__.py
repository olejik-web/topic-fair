"""Публичный API пакета приложения «Ярмарка тем» (FastAPI).

Внешние модули (`routers/`, `services/`) берут зависимости из одного места:

    from app import engine, SessionLocal, settings, get_current_user

Порядок импортов важен: сначала «листовые» модули (config, db, models, schemas,
security, deps), затем сервисы. Сервисы сами импортируют `from app import ...`,
поэтому к моменту их импорта нужные имена уже должны быть определены здесь —
так circular import не возникает.
"""

from .config import settings
from .db import Base, SessionLocal, engine, get_db
from .models import User, UserRole
from .schemas import LoginRequest, TokenResponse, UserOut
from .security import create_access_token, decode_token, hash_password, verify_password
from .deps import get_current_user, require_roles
from .services.auth import authenticate

__all__ = [
    "settings",
    "engine",
    "SessionLocal",
    "Base",
    "get_db",
    "User",
    "UserRole",
    "LoginRequest",
    "TokenResponse",
    "UserOut",
    "create_access_token",
    "decode_token",
    "hash_password",
    "verify_password",
    "get_current_user",
    "require_roles",
    "authenticate",
]
