import builtins
from pathlib import Path

from sqlalchemy.engine import make_url

from app import create_app
from app.config.settings import MYSQL_ENV_NAMES, build_config, database_environment_status


def test_aiven_mysql_url_uses_pymysql_and_required_tls(monkeypatch, tmp_path):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv(
        "DATABASE_URL",
        "mysql://user:password@mysql.example:1234/defaultdb?ssl-mode=REQUIRED",
    )

    config = build_config(str(tmp_path / "instance"))
    url = make_url(config["SQLALCHEMY_DATABASE_URI"])

    assert url.drivername == "mysql+pymysql"
    assert "ssl-mode" not in url.query
    assert config["SQLALCHEMY_ENGINE_OPTIONS"]["connect_args"] == {
        "ssl": {"verify_mode": "none"}
    }


def test_database_url_rejects_unsupported_ssl_mode(monkeypatch, tmp_path):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv(
        "DATABASE_URL",
        "mysql://user:password@mysql.example:1234/defaultdb?ssl-mode=DISABLED",
    )

    try:
        build_config(str(tmp_path / "instance"))
    except ValueError as error:
        assert "ssl-mode=REQUIRED" in str(error)
    else:
        raise AssertionError("Unsupported MySQL SSL modes must be rejected.")


def test_aiven_database_url_verifies_tls_with_configured_ca(monkeypatch, tmp_path):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv(
        "DATABASE_URL",
        "mysql://user:password@mysql.example:1234/defaultdb?ssl-mode=REQUIRED",
    )
    monkeypatch.setenv("DATABASE_SSL_CA", "/etc/secrets/aiven-ca.pem")

    config = build_config(str(tmp_path / "instance"))

    assert config["SQLALCHEMY_ENGINE_OPTIONS"]["connect_args"] == {
        "ssl": {
            "ca": "/etc/secrets/aiven-ca.pem",
            "check_hostname": True,
            "verify_mode": "required",
        }
    }


def test_aiven_database_url_accepts_ca_pem_content(monkeypatch, tmp_path):
    ca_context = object()
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv(
        "DATABASE_URL",
        "mysql://user:password@mysql.example:1234/defaultdb?ssl-mode=REQUIRED",
    )
    monkeypatch.setenv(
        "DATABASE_SSL_CA",
        "-----BEGIN CERTIFICATE-----\nexample\n-----END CERTIFICATE-----",
    )
    monkeypatch.setattr(
        "app.config.settings.ssl.create_default_context",
        lambda *, cadata: ca_context,
    )

    config = build_config(str(tmp_path / "instance"))

    assert config["SQLALCHEMY_ENGINE_OPTIONS"]["connect_args"]["ssl"] is ca_context


def test_mysql_environment_settings_encode_credentials(monkeypatch, tmp_path):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("MYSQL_HOST", "127.0.0.1")
    monkeypatch.setenv("MYSQL_PORT", "3307")
    monkeypatch.setenv("MYSQL_USER", "brain@app")
    monkeypatch.setenv("MYSQL_PASSWORD", "p@ss:word/")
    monkeypatch.setenv("MYSQL_DATABASE", "brain_tumor_db")

    config = build_config(str(tmp_path / "instance"))
    url = make_url(config["SQLALCHEMY_DATABASE_URI"])

    assert url.drivername == "mysql+pymysql"
    assert url.username == "brain@app"
    assert url.password == "p@ss:word/"
    assert url.host == "127.0.0.1"
    assert url.port == 3307
    assert url.database == "brain_tumor_db"


def test_stale_sqlite_url_falls_back_to_complete_mysql_settings(monkeypatch, tmp_path):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///instance/dev.sqlite")
    monkeypatch.setenv("MYSQL_HOST", "mysql.example")
    monkeypatch.setenv("MYSQL_PORT", "3306")
    monkeypatch.setenv("MYSQL_USER", "brain_app")
    monkeypatch.setenv("MYSQL_PASSWORD", "secret")
    monkeypatch.setenv("MYSQL_DATABASE", "brain_tumor_db")
    monkeypatch.setenv("DATABASE_SSL_CA", "/etc/secrets/ca.pem")

    config = build_config(str(tmp_path / "instance"))
    url = make_url(config["SQLALCHEMY_DATABASE_URI"])

    assert url.drivername == "mysql+pymysql"
    assert url.host == "mysql.example"
    assert url.database == "brain_tumor_db"
    assert config["SQLALCHEMY_ENGINE_OPTIONS"]["connect_args"]["ssl"]["ca"] == (
        "/etc/secrets/ca.pem"
    )
    assert database_environment_status()["DATABASE_SOURCE"] == "MYSQL_*"


def test_app_factory_selects_mysql_before_sqlalchemy_init(monkeypatch, tmp_path):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///instance/dev.sqlite")
    monkeypatch.setenv("MYSQL_HOST", "mysql.example")
    monkeypatch.setenv("MYSQL_PORT", "3306")
    monkeypatch.setenv("MYSQL_USER", "brain_app")
    monkeypatch.setenv("MYSQL_PASSWORD", "secret")
    monkeypatch.setenv("MYSQL_DATABASE", "brain_tumor_db")

    app = create_app(
        {
            "AUTO_CREATE_DB": False,
            "UPLOAD_FOLDER": str(tmp_path / "uploads"),
            "REPORT_FOLDER": str(tmp_path / "reports"),
        }
    )

    assert make_url(app.config["SQLALCHEMY_DATABASE_URI"]).drivername == "mysql+pymysql"


def test_local_mysql_environment_takes_priority_over_aiven_url(monkeypatch, tmp_path):
    monkeypatch.setenv("RENDER", "false")
    monkeypatch.setenv(
        "DATABASE_URL",
        "mysql://remote_user:remote_password@aiven.example:1234/defaultdb",
    )
    monkeypatch.setenv("MYSQL_HOST", "127.0.0.1")
    monkeypatch.setenv("MYSQL_PORT", "3306")
    monkeypatch.setenv("MYSQL_USER", "local_user")
    monkeypatch.setenv("MYSQL_PASSWORD", "local_password")
    monkeypatch.setenv("MYSQL_DATABASE", "brain_tumor_db")

    config = build_config(str(tmp_path / "instance"))
    url = make_url(config["SQLALCHEMY_DATABASE_URI"])

    assert url.drivername == "mysql+pymysql"
    assert url.host == "127.0.0.1"
    assert url.username == "local_user"
    assert database_environment_status()["DATABASE_SOURCE"] == "MYSQL_*"


def test_vercel_prefers_mysql_database_url_over_mysql_fields(monkeypatch, tmp_path):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("RENDER", "false")
    monkeypatch.setenv(
        "DATABASE_URL",
        "mysql://aiven_user:aiven_password@mysql.example:1234/defaultdb",
    )
    for name in MYSQL_ENV_NAMES:
        monkeypatch.setenv(name, "local-value")

    config = build_config(str(tmp_path / "instance"))
    url = make_url(config["SQLALCHEMY_DATABASE_URI"])

    assert url.drivername == "mysql+pymysql"
    assert url.host == "mysql.example"
    assert database_environment_status()["DATABASE_SOURCE"] == "DATABASE_URL"


def test_vercel_app_factory_uses_tmp_paths_without_dotenv(monkeypatch, tmp_path):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("RENDER", "false")
    monkeypatch.setenv(
        "DATABASE_URL",
        "mysql://aiven_user:aiven_password@mysql.example:1234/defaultdb",
    )
    monkeypatch.setenv("UPLOAD_FOLDER", "uploads")
    monkeypatch.setenv("REPORT_FOLDER", "reports")
    monkeypatch.setattr("app.tempfile.gettempdir", lambda: str(tmp_path))
    import_builtin = builtins.__import__

    def reject_dotenv(name, *args, **kwargs):
        if name == "dotenv":
            raise ModuleNotFoundError("No module named 'dotenv'")
        return import_builtin(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", reject_dotenv)

    app = create_app({"AUTO_CREATE_DB": False})

    assert Path(app.instance_path) == tmp_path / "brain-tumor" / "instance"
    assert Path(app.config["UPLOAD_FOLDER"]) == tmp_path / "brain-tumor" / "uploads"
    assert Path(app.config["REPORT_FOLDER"]) == tmp_path / "brain-tumor" / "reports"


def test_database_environment_diagnostics_only_report_presence(monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL",
        "mysql://private_user:private_password@mysql.example/database",
    )
    for name in MYSQL_ENV_NAMES:
        monkeypatch.setenv(name, "private-value")

    status = database_environment_status()

    assert status["DATABASE_URL_PRESENT"] is True
    assert status["DATABASE_URL_DIALECT"] == "mysql"
    assert status["MYSQL_CONFIGURATION_COMPLETE"] is True
    assert "private_password" not in repr(status)
    assert "private-value" not in repr(status)


def test_sqlite_url_is_rejected_outside_tests(monkeypatch, tmp_path):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///instance/dev.sqlite")
    for name in MYSQL_ENV_NAMES:
        monkeypatch.delenv(name, raising=False)

    try:
        build_config(str(tmp_path / "instance"))
    except RuntimeError as error:
        assert "SQLite is disabled" in str(error)
    else:
        raise AssertionError("SQLite must not be used by normal app startup.")


def test_missing_mysql_settings_fail_outside_tests(monkeypatch, tmp_path):
    monkeypatch.setenv("RENDER", "true")
    for name in ("DATABASE_URL", *MYSQL_ENV_NAMES):
        monkeypatch.delenv(name, raising=False)

    try:
        build_config(str(tmp_path / "instance"))
    except RuntimeError as error:
        assert "MySQL configuration is missing" in str(error)
    else:
        raise AssertionError("Missing production MySQL configuration must fail.")
