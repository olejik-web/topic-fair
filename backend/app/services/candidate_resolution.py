"""Сопоставление введённых преподавателем ФИО с активными студентами."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import User, UserRole


class CandidateNameResolutionError(ValueError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _normalized_name(value: str) -> str:
    return " ".join(value.split()).casefold()


def resolve_candidate_names(db: Session, names: list[str]) -> list[User]:
    if not names:
        return []

    normalized_names = [_normalized_name(name) for name in names]
    normalized_full_name = func.lower(func.trim(func.regexp_replace(User.full_name, r"\s+", " ", "g")))
    stmt = select(User, normalized_full_name).where(
        User.role == UserRole.student,
        User.is_active.is_(True),
        normalized_full_name.in_(set(normalized_names)),
    )

    matches_by_name: dict[str, list[User]] = {}
    for student, normalized_name in db.execute(stmt):
        matches_by_name.setdefault(normalized_name, []).append(student)

    resolved: list[User] = []
    for name in normalized_names:
        matches = matches_by_name.get(name, [])
        if not matches:
            raise CandidateNameResolutionError("candidate_not_found")
        if len(matches) > 1:
            raise CandidateNameResolutionError("candidate_ambiguous")
        resolved.append(matches[0])

    return resolved
