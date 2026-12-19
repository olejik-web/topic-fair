"""Публичный API пакета приложения «Ярмарка тем» (FastAPI).

Внешние модули (`routers/`, `services/`) берут зависимости из одного места:

    from app import engine, SessionLocal, settings, get_current_user

Порядок импортов важен: сначала «листовые» модули (config, db, models, schemas,
security, deps), затем сервисы. Сервисы сами импортируют `from app import ...`,
поэтому к моменту их импорта нужные имена уже должны быть определены здесь —
так circular import не возникает.
"""

from .authorization import (
    _POLICY,
    BusinessAction,
    _bearer,
    check_round_deadline,
    get_current_user_from_token,
    require_permission,
)
from .config import settings
from .db import Base, SessionLocal, engine, get_db
from .deps import get_current_user, require_roles
from .models import AllocationResult, PreferenceChange, Round, StudentPreference, Topic, User, UserRole
from .schemas import (
    LoginRequest,
    MyResultOut,
    PreferenceList,
    PreferenceOut,
    ResultExplanationOut,
    RoundCreateIn,
    RoundDeadlineUpdateIn,
    RoundOut,
    TokenResponse,
    TopicAvailableOut,
    TopicCreate,
    TopicOut,
    UserOut,
)
from .security import create_access_token, decode_token, hash_password, verify_password
from .services.allocation_run import ensure_round_allocation, get_student_result
from .services.auth import authenticate

__all__ = [
    "settings",
    "engine",
    "SessionLocal",
    "Base",
    "get_db",
    "User",
    "UserRole",
    "Round",
    "Topic",
    "StudentPreference",
    "PreferenceChange",
    "AllocationResult",
    "LoginRequest",
    "TokenResponse",
    "UserOut",
    "RoundOut",
    "RoundCreateIn",
    "RoundDeadlineUpdateIn",
    "TopicCreate",
    "TopicOut",
    "TopicAvailableOut",
    "PreferenceList",
    "PreferenceOut",
    "MyResultOut",
    "ResultExplanationOut",
    "create_access_token",
    "decode_token",
    "hash_password",
    "verify_password",
    "get_current_user",
    "require_roles",
    "authenticate",
    "ensure_round_allocation",
    "get_student_result",
    "BusinessAction",
    "_POLICY",
    "_bearer",
    "check_round_deadline",
    "get_current_user_from_token",
    "require_permission",
]
