"""Инициализация локального окружения «Ярмарки тем» (задача JWT-CONFIG-02).

Скрипт создаёт или дополняет файл ``.env`` в корне репозитория. Этот файл читают
Docker Compose и приложение (см. ``app/config.py``).

* Если ``.env`` нет, он создаётся из ``.env.example``.
* Если ``.env`` есть, в конец добавляются только отсутствующие в нём переменные из ``.env.example``.
* Если ``JWT_SECRET`` не задан, генерируется криптографически стойкое значение модулем ``secrets``.
  Длина ключа соответствует алгоритму ``JWT_ALGORITHM`` (по умолчанию HS256).

Гарантии:

* существующие непустые значения в ``.env`` и переменные окружения процесса не перезаписываются;
* повторный запуск ничего не меняет (идемпотентность);
* значения секретов не выводятся в консоль и логи.

Запуск из корня репозитория::

    python backend/scripts/init_env.py

Используется только стандартная библиотека Python.
"""

from __future__ import annotations

import argparse
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV_FILE = REPO_ROOT / ".env"
DEFAULT_TEMPLATE = REPO_ROOT / ".env.example"

SECRET_KEY = "JWT_SECRET"
ALGORITHM_KEY = "JWT_ALGORITHM"
# Совпадает со значением по умолчанию Settings.jwt_algorithm в app/config.py.
DEFAULT_ALGORITHM = "HS256"
# Длина ключа HMAC — не меньше размера выхода хеш-функции (RFC 7518, разд. 3.2).
SECRET_BYTES = {"HS256": 32, "HS384": 48, "HS512": 64}
# Совпадает с ограничением min_length у Settings.jwt_secret.
MIN_SECRET_LENGTH = 32

SECRET_GENERATED = "generated"
SECRET_KEPT = "kept"
SECRET_FROM_ENVIRONMENT = "from_environment"

_ASSIGNMENT_RE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")


class InitEnvError(Exception):
    """Ошибка, после которой инициализация невозможна. Сообщение не содержит секретов."""


@dataclass
class InitResult:
    """Итог инициализации. Значения секретов здесь намеренно не хранятся."""

    env_file: Path
    created: bool = False
    added_keys: list[str] = field(default_factory=list)
    secret_status: str = SECRET_KEPT
    algorithm: str = DEFAULT_ALGORITHM
    problems: list[str] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return self.created or bool(self.added_keys) or self.secret_status == SECRET_GENERATED


def _unquote(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    # Комментарий в конце строки отделяется пробелом: KEY=value # комментарий
    return re.split(r"\s+#", value, maxsplit=1)[0].strip()


def parse_env_lines(lines: Iterable[str]) -> dict[str, str]:
    """Разбирает строки формата KEY=VALUE. При повторе ключа действует последнее значение."""
    values: dict[str, str] = {}
    for line in lines:
        match = _ASSIGNMENT_RE.match(line)
        if match:
            values[match.group(1)] = _unquote(match.group(2))
    return values


def generate_secret(algorithm: str) -> str:
    """Возвращает случайный секрет для HMAC-алгоритма JWT (urlsafe base64 без паддинга)."""
    nbytes = SECRET_BYTES.get(algorithm.upper())
    if nbytes is None:
        supported = ", ".join(SECRET_BYTES)
        raise InitEnvError(
            f"алгоритм {ALGORITHM_KEY}={algorithm!r} не поддерживается скриптом; "
            f"поддерживаются симметричные алгоритмы: {supported}"
        )
    return secrets.token_urlsafe(nbytes)


def _read_text(path: Path) -> str:
    # newline="" сохраняет исходные окончания строк (CRLF/LF) без преобразования.
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return handle.read()


def _atomic_write(path: Path, text: str) -> None:
    """Записывает файл через временный файл в том же каталоге и атомарную замену."""
    fd, tmp_name = tempfile.mkstemp(prefix=f"{path.name}.", suffix=".tmp", dir=path.parent)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        if path.exists():
            shutil.copymode(path, tmp_path)
        # Новый файл получает права 0600 от mkstemp (на POSIX): секрет читает только владелец.
        os.replace(tmp_path, path)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def init_env(
    env_file: Path = DEFAULT_ENV_FILE,
    template: Path = DEFAULT_TEMPLATE,
    environ: Mapping[str, str] | None = None,
) -> InitResult:
    """Создаёт или дополняет env_file. Повторный вызов ничего не меняет."""
    environ = os.environ if environ is None else environ
    result = InitResult(env_file=env_file)

    template_text = _read_text(template) if template.exists() else None
    if env_file.exists():
        text = _read_text(env_file)
    elif template_text is not None:
        text = template_text
        result.created = True
    else:
        raise InitEnvError(f"не найден ни {env_file}, ни шаблон {template}")

    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    current = parse_env_lines(lines)

    if not result.created and template_text is not None:
        for key, value in parse_env_lines(template_text.splitlines()).items():
            if key not in current and key != SECRET_KEY:
                lines.append(f"{key}={value}")
                current[key] = value
                result.added_keys.append(key)

    result.algorithm = environ.get(ALGORITHM_KEY) or current.get(ALGORITHM_KEY) or DEFAULT_ALGORITHM
    file_secret = current.get(SECRET_KEY, "")
    env_secret = environ.get(SECRET_KEY, "")

    if file_secret:
        result.secret_status = SECRET_KEPT
        existing = file_secret
    elif env_secret:
        # Переменная окружения процесса имеет приоритет над .env и не перезаписывается.
        result.secret_status = SECRET_FROM_ENVIRONMENT
        existing = env_secret
    else:
        secret = generate_secret(result.algorithm)
        assignment = f"{SECRET_KEY}={secret}"
        indexes = [i for i, line in enumerate(lines) if (m := _ASSIGNMENT_RE.match(line)) and m.group(1) == SECRET_KEY]
        if indexes:
            lines[indexes[-1]] = assignment
        else:
            lines.append(assignment)
        result.secret_status = SECRET_GENERATED
        existing = secret

    if len(existing) < MIN_SECRET_LENGTH:
        result.problems.append(
            f"{SECRET_KEY} короче {MIN_SECRET_LENGTH} символов: приложение не запустится. "
            f"Удалите значение {SECRET_KEY} и запустите скрипт снова, чтобы сгенерировать новое."
        )

    if result.changed:
        _atomic_write(env_file, newline.join(lines) + newline)
    return result


def is_git_ignored(path: Path) -> bool | None:
    """True/False — исключён ли файл из Git; None — проверить нельзя (нет git или не репозиторий)."""
    git = shutil.which("git")
    if git is None:
        return None
    try:
        completed = subprocess.run(  # noqa: S603 — фиксированные аргументы, без shell
            [git, "check-ignore", "-q", str(path)],
            cwd=path.parent,
            capture_output=True,
            check=False,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return {0: True, 1: False}.get(completed.returncode)


def _report(result: InitResult, template: Path) -> None:
    path = result.env_file
    if result.created:
        print(f"Создан файл {path} из шаблона {template.name}.")
    else:
        print(f"Используется существующий файл {path}.")
    if result.added_keys:
        print("Добавлены недостающие переменные: " + ", ".join(result.added_keys) + ".")
    if result.secret_status == SECRET_GENERATED:
        nbytes = SECRET_BYTES[result.algorithm.upper()]
        print(
            f"{SECRET_KEY} сгенерирован ({result.algorithm}, {nbytes} байт) и сохранён в .env. Значение не выводится."
        )
    elif result.secret_status == SECRET_FROM_ENVIRONMENT:
        print(f"{SECRET_KEY} задан в переменных окружения — в .env он не записывался.")
    else:
        print(f"{SECRET_KEY} уже задан в .env — оставлен без изменений.")
    if not result.changed:
        print("Изменений нет: окружение уже инициализировано.")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Создаёт или дополняет .env и генерирует JWT_SECRET, если он не задан.",
    )
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV_FILE, help="путь к .env (по умолчанию корень)")
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE, help="шаблон (по умолчанию .env.example)")
    args = parser.parse_args(argv)

    try:
        result = init_env(args.env_file, args.template)
    except InitEnvError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"Ошибка доступа к файлу {error.filename}: {error.strerror}", file=sys.stderr)
        return 1

    _report(result, args.template)
    if is_git_ignored(result.env_file) is False:
        print(f"Внимание: {result.env_file} не исключён из Git. Добавьте его в .gitignore.", file=sys.stderr)
    for problem in result.problems:
        print(f"Ошибка: {problem}", file=sys.stderr)
    return 1 if result.problems else 0


if __name__ == "__main__":
    sys.exit(main())
