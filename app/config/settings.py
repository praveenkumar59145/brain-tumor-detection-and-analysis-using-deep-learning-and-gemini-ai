import os
import secrets
from pathlib import Path

from sqlalchemy.engine import URL, make_url


def _database_settings() -> tuple[str, dict]:
    configured_url = os.getenv("DATABASE_URL")
    if configured_url:
        url = make_url(configured_url)
        if url.drivername == "mysql":
            url = url.set(drivername="mysql+pymysql")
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
    return URL.create(
        "mysql+pymysql",
        username=os.getenv("MYSQL_USER", "brain_app"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DATABASE", "brain_tumor_db"),
        query={"charset": "utf8mb4"},
    ).render_as_string(hide_password=False), {"pool_pre_ping": True}


def build_config(instance_path: str) -> dict:
    project_path = Path(instance_path).parent
    database_uri, engine_options = _database_settings()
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
