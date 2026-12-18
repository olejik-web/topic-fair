"""Тесты скрипта инициализации окружения (JWT-CONFIG-02). Работают только с временными файлами."""

import base64

import pytest
from pydantic import ValidationError

from app.config import Settings
from scripts.init_env import (
    SECRET_FROM_ENVIRONMENT,
    SECRET_GENERATED,
    SECRET_KEPT,
    InitEnvError,
    init_env,
    main,
    parse_env_lines,
)

TEMPLATE = (
    "# Образец окружения\n"
    "JWT_SECRET=\n"
    "\n"
    "DATABASE_URL=postgresql+psycopg://app:app@localhost:5432/app\n"
    "CORS_ORIGINS=http://localhost:5173\n"
)


@pytest.fixture
def paths(tmp_path):
    template = tmp_path / ".env.example"
    template.write_text(TEMPLATE, encoding="utf-8")
    return tmp_path / ".env", template


def read_values(path):
    return parse_env_lines(path.read_text(encoding="utf-8").splitlines())


def urlsafe_bytes(secret):
    return base64.urlsafe_b64decode(secret + "=" * (-len(secret) % 4))


def test_first_run_creates_env_with_generated_secret(paths):
    env_file, template = paths

    result = init_env(env_file, template, environ={})

    assert result.created and result.secret_status == SECRET_GENERATED and not result.problems
    values = read_values(env_file)
    assert len(urlsafe_bytes(values["JWT_SECRET"])) == 32
    assert values["DATABASE_URL"] == "postgresql+psycopg://app:app@localhost:5432/app"
    assert values["CORS_ORIGINS"] == "http://localhost:5173"
    assert "# Образец окружения" in env_file.read_text(encoding="utf-8")


def test_repeated_run_is_idempotent(paths):
    env_file, template = paths
    init_env(env_file, template, environ={})
    before = env_file.read_bytes()

    result = init_env(env_file, template, environ={})

    assert env_file.read_bytes() == before
    assert result.secret_status == SECRET_KEPT and not result.changed


def test_existing_values_are_not_overwritten_and_missing_keys_added(paths):
    env_file, template = paths
    secret = "x" * 48
    env_file.write_text(f"JWT_SECRET={secret}\nDATABASE_URL=postgresql+psycopg://me:pw@host:5432/db\n", "utf-8")

    result = init_env(env_file, template, environ={})

    values = read_values(env_file)
    assert values["JWT_SECRET"] == secret
    assert values["DATABASE_URL"] == "postgresql+psycopg://me:pw@host:5432/db"
    assert values["CORS_ORIGINS"] == "http://localhost:5173"
    assert result.added_keys == ["CORS_ORIGINS"] and result.secret_status == SECRET_KEPT


def test_empty_secret_is_filled_in_place_keeping_comments_and_crlf(paths):
    env_file, template = paths
    env_file.write_bytes(b"# my comment\r\nJWT_SECRET=\r\nDATABASE_URL=a\r\nCORS_ORIGINS=b\r\n")

    init_env(env_file, template, environ={})

    raw = env_file.read_bytes()
    assert raw.startswith(b"# my comment\r\nJWT_SECRET=")
    assert b"\n" not in raw.replace(b"\r\n", b"")
    assert raw.count(b"JWT_SECRET=") == 1
    assert read_values(env_file)["DATABASE_URL"] == "a"


def test_process_environment_variable_is_not_overridden(paths):
    env_file, template = paths

    result = init_env(env_file, template, environ={"JWT_SECRET": "e" * 40})

    assert result.secret_status == SECRET_FROM_ENVIRONMENT
    assert read_values(env_file)["JWT_SECRET"] == ""


@pytest.mark.parametrize(("algorithm", "nbytes"), [("HS256", 32), ("HS384", 48), ("HS512", 64)])
def test_secret_length_matches_algorithm(paths, algorithm, nbytes):
    env_file, template = paths

    init_env(env_file, template, environ={"JWT_ALGORITHM": algorithm})

    assert len(urlsafe_bytes(read_values(env_file)["JWT_SECRET"])) == nbytes


def test_algorithm_from_env_file_is_used(paths):
    env_file, template = paths
    env_file.write_text("JWT_ALGORITHM=HS512\nJWT_SECRET=\n", encoding="utf-8")

    init_env(env_file, template, environ={})

    assert len(urlsafe_bytes(read_values(env_file)["JWT_SECRET"])) == 64


def test_unsupported_algorithm_fails_without_writing(paths):
    env_file, template = paths

    with pytest.raises(InitEnvError):
        init_env(env_file, template, environ={"JWT_ALGORITHM": "RS256"})

    assert not env_file.exists()


def test_missing_env_and_template_fails(tmp_path):
    with pytest.raises(InitEnvError):
        init_env(tmp_path / ".env", tmp_path / ".env.example", environ={})


def test_short_existing_secret_is_kept_and_reported(paths):
    env_file, template = paths
    env_file.write_text("JWT_SECRET=short\n", encoding="utf-8")

    result = init_env(env_file, template, environ={})

    assert read_values(env_file)["JWT_SECRET"] == "short"
    assert result.problems


def test_cli_never_prints_secret(paths, capsys, monkeypatch):
    env_file, template = paths
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.delenv("JWT_ALGORITHM", raising=False)

    assert main(["--env-file", str(env_file), "--template", str(template)]) == 0
    assert main(["--env-file", str(env_file), "--template", str(template)]) == 0

    secret = read_values(env_file)["JWT_SECRET"]
    captured = capsys.readouterr()
    assert secret not in captured.out and secret not in captured.err
    assert "Изменений нет" in captured.out


def test_application_reads_same_secret_after_restart(paths, monkeypatch):
    env_file, template = paths
    monkeypatch.delenv("JWT_SECRET", raising=False)
    init_env(env_file, template, environ={})
    expected = read_values(env_file)["JWT_SECRET"]

    first_start = Settings(_env_file=env_file)
    init_env(env_file, template, environ={})
    second_start = Settings(_env_file=env_file)

    assert first_start.jwt_secret == second_start.jwt_secret == expected


def test_application_does_not_start_without_secret(monkeypatch):
    monkeypatch.delenv("JWT_SECRET", raising=False)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)
