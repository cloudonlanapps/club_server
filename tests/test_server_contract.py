"""The server repo contract of server_hosting_scripts' product config
standard (#161): club_server_migrate and club_server_bootstrap take no
arguments, and the bootstrap password is read as the app reads its settings,
never from the command line."""

from pathlib import Path

import pytest

from club_server import bootstrap, migrate


@pytest.mark.parametrize("main", [bootstrap.main, migrate.main])
def test_should_refuse_arguments(main, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("sys.argv", ["script", "devboot"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1


def test_should_read_the_password_from_the_environment_first(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    secret = tmp_path / "bootstrap_password"
    _ = secret.write_text("from-file\n")
    monkeypatch.setenv("BOOTSTRAP_PASSWORD", "from-env")
    assert bootstrap.password_from_environment(secret) == "from-env"


def test_should_read_the_password_from_the_secret_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    secret = tmp_path / "bootstrap_password"
    _ = secret.write_text("from-file\n")
    monkeypatch.delenv("BOOTSTRAP_PASSWORD", raising=False)
    assert bootstrap.password_from_environment(secret) == "from-file"


def test_should_refuse_to_start_without_a_password(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.delenv("BOOTSTRAP_PASSWORD", raising=False)
    monkeypatch.setattr(bootstrap, "SECRET_FILE", tmp_path / "missing")
    monkeypatch.setattr("sys.argv", ["club_server_bootstrap"])
    with pytest.raises(SystemExit) as exc:
        bootstrap.main()
    assert exc.value.code == 1


def test_should_find_alembic_ini_beside_the_package():
    assert migrate.ALEMBIC_INI.is_file()
