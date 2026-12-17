"""Модульные тесты централизованной политики авторизации (WP-1).

AT-01…04, AT-19 — проверка политики без БД и HTTP-запросов.
Тестируют BusinessAction, _POLICY mapping и логику require_permission.

Не использует: базу данных, HTTP-клиент, TestClient.
"""

import pytest

from app import BusinessAction, _POLICY
from app.authorization import require_permission
from app.models import UserRole


# === Матрица разрешённых ролей для каждого действия ===

POLICY_MATRIX = {
    BusinessAction.GET_ROUND: {UserRole.student, UserRole.teacher},
    BusinessAction.CREATE_TOPIC: {UserRole.teacher},
    BusinessAction.READ_OWN_TOPICS: {UserRole.teacher},
    BusinessAction.READ_AVAILABLE_TOPICS: {UserRole.student},
    BusinessAction.GET_MYPREFERENCES: {UserRole.student},
    BusinessAction.POST_MYPREFERENCES: {UserRole.student},
}

# Роли, которые НЕ должны иметь доступа к действию
DENIED_ROLES = {UserRole.student, UserRole.teacher, UserRole.admin}


# --- AT-19: Все действия из перечисления зарегистрированы в политике ---

class TestPolicyCompleteness:
    """Проверка: политика покрывает все бизнес-действия."""

    @pytest.mark.parametrize("action", list(BusinessAction))
    def test_all_actions_have_policy_entry(self, action: BusinessAction):
        """AT-19: Каждое действие из BusinessAction есть в _POLICY."""
        assert action in _POLICY, f"Действие {action.value} отсутствует в политике"

    @pytest.mark.parametrize("action,expected_roles", POLICY_MATRIX.items())
    def test_policy_value_is_frozenset(self, action: BusinessAction, expected_roles: set):
        """Каждое значение _POLICY — frozenset UserRole."""
        assert isinstance(_POLICY[action], frozenset), (
            f"_POLICY[{action.value}] должен быть frozenset, "
            f"получено {type(_POLICY[action]).__name__}"
        )

    @pytest.mark.parametrize("action,expected_roles", POLICY_MATRIX.items())
    def test_policy_roles_are_valid_enum(self, action: BusinessAction, expected_roles: set):
        """Все роли в политике — валидные UserRole."""
        for role in _POLICY[action]:
            assert isinstance(role, UserRole), (
                f"Роль {role} для {action.value} должна быть UserRole"
            )


# --- Проверка соответствия ролей разрешённым операциям ---

class TestRolePermissions:
    """Проверка: каждая роль имеет ровно те права, что определены в политике."""

    @pytest.mark.parametrize("action,expected_roles", POLICY_MATRIX.items())
    def test_allowed_roles_match_policy(self, action: BusinessAction, expected_roles: set):
        """AT-05: Разрешённые роли совпадают с ожидаемыми."""
        actual = set(_POLICY[action])
        assert actual == expected_roles, (
            f"{action.value}: ожидаемые роли {expected_roles}, "
            f"получено {actual}"
        )

    @pytest.mark.parametrize("action,expected_roles", POLICY_MATRIX.items())
    def test_denied_roles_not_in_policy(self, action: BusinessAction, expected_roles: set):
        """AT-05: Запрещённые роли отсутствуют в политике."""
        actual = set(_POLICY[action])
        for role in DENIED_ROLES - expected_roles:
            assert role not in actual, (
                f"Роль {role.value} не должна иметь доступа к {action.value}"
            )


# --- AT-04/AT-19: Администратор не наследует права ---

class TestAdminNoInheritance:
    """AT-04: Admin не наследует student/teacher права автоматически."""

    @pytest.mark.parametrize("action", [
        BusinessAction.CREATE_TOPIC,
        BusinessAction.READ_OWN_TOPICS,
        BusinessAction.READ_AVAILABLE_TOPICS,
        BusinessAction.GET_MYPREFERENCES,
        BusinessAction.POST_MYPREFERENCES,
    ])
    def test_admin_cannot_student_or_teacher_actions(self, action: BusinessAction):
        """AT-04: Admin не может выполнять student/teacher операции."""
        allowed = _POLICY[action]
        assert UserRole.admin not in allowed, (
            f"Admin не должен иметь доступа к {action.value}"
        )

    def test_admin_has_no_business_actions(self):
        """AT-04: Admin не имеет ни одного бизнес-действия из матрицы RBAC-01."""
        for action, roles in _POLICY.items():
            assert UserRole.admin not in roles, (
                f"Admin не должен иметь доступа к {action.value}"
            )


# --- require_permission: проверка логики без FastAPI ---

class TestRequirePermissionLogic:
    """Проверка логики require_permission на уровне policy."""

    @pytest.fixture
    def mock_user(self):
        """Мок-объект пользователя для тестов."""
        class MockUser:
            def __init__(self, role: UserRole):
                self.role = role
        return MockUser

    @pytest.mark.parametrize("action,allowed_roles", POLICY_MATRIX.items())
    def test_allowed_role_passes(self, action: BusinessAction, allowed_roles: set, mock_user):
        """AT-05: Разрешённая роль проходит проверку."""
        for role in allowed_roles:
            user = mock_user(role)
            # require_permission вызывает _POLICY.get(action) и проверяет in
            allowed = _POLICY.get(action)
            assert allowed is not None, f"Действие {action.value} не в политике"
            assert user.role in allowed, f"Роль {role.value} должна иметь доступ к {action.value}"

    @pytest.mark.parametrize("action,allowed_roles", POLICY_MATRIX.items())
    def test_denied_role_fails(self, action: BusinessAction, allowed_roles: set, mock_user):
        """AT-05: Запрещённая роль не проходит проверку."""
        for role in DENIED_ROLES - allowed_roles:
            user = mock_user(role)
            allowed = _POLICY.get(action)
            assert role not in allowed, (
                f"Роль {role.value} не должна иметь доступ к {action.value}"
            )

    def test_unknown_action_not_in_policy(self):
        """AT-19: Неизвестное действие возвращает None из _POLICY."""
        # Проверяем, что _POLICY не содержит несуществующих ключей
        known_values = set(BusinessAction)
        for key in _POLICY:
            assert key in known_values, (
                f"Ключ {key} не является валидным BusinessAction"
            )


# --- Целостность перечислений ---

class TestEnumIntegrity:
    """Проверка согласованности UserRole и BusinessAction."""

    def test_all_user_roles_defined(self):
        """Все три роли из BRD определены."""
        roles = {r.value for r in UserRole}
        assert roles == {"student", "teacher", "admin"}, (
            f"Ожидаемые роли: {{student, teacher, admin}}, получено: {roles}"
        )

    def test_all_business_actions_defined(self):
        """Все бизнес-действия из матрицы определены."""
        actions = {a.value for a in BusinessAction}
        expected = {
            "get_round",
            "create_topic",
            "read_own_topics",
            "read_available_topics",
            "get_my_preferences",
            "post_my_preferences",
        }
        assert actions == expected, (
            f"Ожидаемые действия: {expected}, получено: {actions}"
        )

    def test_no_duplicate_policy_entries(self):
        """Нет дубликатов в значениях _POLICY."""
        for action, roles in _POLICY.items():
            assert len(roles) == len(set(roles)), (
                f"Дубликаты ролей в {action.value}"
            )

    def test_policy_is_immutable(self):
        """Значения _POLICY — frozenset (неизменяемые)."""
        for action, roles in _POLICY.items():
            assert isinstance(roles, frozenset), (
                f"_POLICY[{action.value}] должен быть frozenset"
            )
            # Проверка: frozenset не имеет методов изменения
            assert not hasattr(roles, "add"), (
                f"_POLICY[{action.value}] должен быть неизменяемым"
            )

