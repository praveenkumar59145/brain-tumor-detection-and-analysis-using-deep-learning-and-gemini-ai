from sqlalchemy.engine import make_url

from app.config.settings import build_config


def test_aiven_mysql_url_uses_pymysql_and_required_tls(monkeypatch, tmp_path):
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


def test_mysql_environment_settings_encode_credentials(monkeypatch, tmp_path):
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


def test_sqlite_url_is_rejected_outside_tests(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///instance/dev.sqlite")

    try:
        build_config(str(tmp_path / "instance"))
    except RuntimeError as error:
        assert "SQLite is disabled" in str(error)
    else:
        raise AssertionError("SQLite must not be used by normal app startup.")


def test_missing_mysql_settings_fail_outside_tests(monkeypatch, tmp_path):
    for name in (
        "DATABASE_URL",
        "MYSQL_HOST",
        "MYSQL_USER",
        "MYSQL_PASSWORD",
        "MYSQL_DATABASE",
    ):
        monkeypatch.delenv(name, raising=False)

    try:
        build_config(str(tmp_path / "instance"))
    except RuntimeError as error:
        assert "MySQL configuration is missing" in str(error)
    else:
        raise AssertionError("Missing production MySQL configuration must fail.")
