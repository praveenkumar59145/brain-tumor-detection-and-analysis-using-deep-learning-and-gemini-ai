import os
import secrets
from pathlib import Path

from sqlalchemy.engine import URL, make_url


def _database_settings(testing: bool = False) -> tuple[str, dict]:
    configured_url = (os.getenv("DATABASE_URL") or "").strip()
    if configured_url:
        url = make_url(configured_url)
        if url.drivername.startswith("sqlite"):
            if testing:
                return url.render_as_string(hide_password=False), {"pool_pre_ping": True}
            raise RuntimeError(
                "SQLite is disabled for application startup. Configure a MySQL "
                "DATABASE_URL or MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, and "
                "MYSQL_DATABASE."
            )
        if url.drivername == "mysql":
            url = url.set(drivername="mysql+pymysql")
        elif url.drivername != "mysql+pymysql":
            raise RuntimeError(
                "DATABASE_URL must use mysql:// or mysql+pymysql://; SQLite and "
                "other database drivers are not supported."
            )
        if not url.host or not url.database or not url.username:
            raise RuntimeError(
                "DATABASE_URL must include a MySQL host, database name, and username."
            )
        query = dict(url.query)
        ssl_mode = query.pop("ssl-mode", None)
        ssl_ca = os.getenv("DATABASE_SSL_CA")
        engine_options = {"pool_pre_ping": True}
        if ssl_mode is not None:
            if str(ssl_mode).strip().upper() != "REQUIRED":
                raise ValueError("DATABASE_URL only supports MySQL ssl-mode=REQUIRED.")
        if ssl_mode is not None or ssl_ca:
            ssl_options = (
                {"ca": ssl_ca, "check_hostname": True, "verify_mode": "required"}
                if ssl_ca
                else {"verify_mode": "none"}
            )
            engine_options["connect_args"] = {"ssl": ssl_options}
        return url.set(query=query).render_as_string(hide_password=False), engine_options

    required_settings = ("MYSQL_HOST", "MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_DATABASE")
    missing_settings = [name for name in required_settings if not (os.getenv(name) or "").strip()]
    if missing_settings:
        if testing:
            return "sqlite:///:memory:", {"pool_pre_ping": True}
        raise RuntimeError(
            "MySQL configuration is missing. Set DATABASE_URL or provide "
            + ", ".join(required_settings)
            + "."
        )
    try:
        port = int(os.getenv("MYSQL_PORT") or "3306")
    except ValueError as error:
        raise RuntimeError("MYSQL_PORT must be an integer.") from error

    return URL.create(
        "mysql+pymysql",
        username=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"],
        host=os.environ["MYSQL_HOST"],
        port=port,
        database=os.environ["MYSQL_DATABASE"],
        query={"charset": "utf8mb4"},
    ).render_as_string(hide_password=False), {"pool_pre_ping": True}


def build_config(instance_path: str, testing: bool = False) -> dict:
    project_path = Path(instance_path).parent
    database_uri, engine_options = _database_settings(testing=testing)
    return {
        "SECRET_KEY": os.getenv("SECRET_KEY") or secrets.token_urlsafe(32),
        "SQLALCHEMY_DATABASE_URI": database_uri,
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "SQLALCHEMY_ENGINE_OPTIONS": engine_options,
        "GEMINI_API_KEY": os.getenv("GEMINI_API_KEY", ""),
        "GEMINI_MODEL": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        "UPLOAD_FOLDER": os.getenv("UPLOAD_FOLDER", str(project_path / "uploads")),
        "REPORT_FOLDER": os.getenv("REPORT_FOLDER", str(project_path / "reports")),
        "MAX_UPLOAD_BYTES": int(os.getenv("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024))),
        "MAX_CONTENT_LENGTH": int(os.getenv("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024))) + 64 * 1024,
        "AUTO_CREATE_DB": os.getenv("AUTO_CREATE_DB", "1") == "1",
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": os.getenv("SESSION_COOKIE_SECURE", "0") == "1",
        "REMEMBER_COOKIE_HTTPONLY": True,
        "WTF_CSRF_TIME_LIMIT": 3600,
    }
