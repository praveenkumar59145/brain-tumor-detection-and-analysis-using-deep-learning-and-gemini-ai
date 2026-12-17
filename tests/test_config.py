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
