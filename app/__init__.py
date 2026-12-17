import os
import tempfile
from pathlib import Path

from flask import Flask, render_template
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from sqlalchemy.exc import SQLAlchemyError

from app.config import build_config
from app.config.settings import database_environment_status
from app.extensions import db

csrf = CSRFProtect()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "info"

def create_app(test_config=None):
    vercel = (os.getenv("VERCEL") or "").strip().lower() in {"1", "true"}
    if not vercel:
        from dotenv import load_dotenv

        load_dotenv()
        vercel = (os.getenv("VERCEL") or "").strip().lower() in {"1", "true"}
    if vercel:
        instance_root = Path(tempfile.gettempdir()) / "brain-tumor"
        app = Flask(
            __name__,
            instance_path=str(instance_root / "instance"),
            instance_relative_config=True,
        )
    else:
        app = Flask(__name__, instance_relative_config=True)
    instance_path = Path(app.instance_path)
    instance_path.mkdir(parents=True, exist_ok=True)
    testing = bool(test_config and test_config.get("TESTING"))
    app.logger.warning(
        "Database environment presence (values redacted): %s",
        database_environment_status(),
    )
    app.config.from_mapping(build_config(str(instance_path), testing=testing))
    if vercel:
        app.config["UPLOAD_FOLDER"] = str(instance_root / "uploads")
        app.config["REPORT_FOLDER"] = str(instance_root / "reports")
    if test_config:
        app.config.update(test_config)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["REPORT_FOLDER"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)

    from app.models import AnalysisReport, Scan, User  # noqa: F401
    from app.routes.admin import admin_bp
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp)

    @app.cli.command("create-admin")
    def create_admin():
        """Create an administrator using interactive prompts."""
        import click
        from email_validator import EmailNotValidError, validate_email

        name = click.prompt("Administrator name").strip()
        try:
            email = validate_email(
                click.prompt("Administrator email").strip(),
                check_deliverability=False,
            ).normalized
        except EmailNotValidError as error:
            raise click.ClickException("Enter a valid email address.") from error
        if User.query.filter_by(email=email).first():
            raise click.ClickException("An account with that email already exists.")
        password = click.prompt("Password (at least 10 characters)", hide_input=True, confirmation_prompt=True)
        if len(password) < 10:
            raise click.ClickException("The password must contain at least 10 characters.")
        user = User(name=name, email=email, role="admin")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"Administrator account created for {email}.")

    @login_manager.user_loader
    def load_user(user_id):
        user = db.session.get(User, int(user_id))
        return user if user and user.is_active else None

    @app.errorhandler(413)
    def file_too_large(_error):
        max_mb = app.config["MAX_UPLOAD_BYTES"] / (1024 * 1024)
        return render_template("error.html", message=f"The uploaded file exceeds the {max_mb:g} MB limit."), 413

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", message="The requested page was not found."), 404

    if app.config["AUTO_CREATE_DB"]:
        with app.app_context():
            try:
                db.create_all()
            except SQLAlchemyError as error:
                app.logger.exception("Database initialization failed")
                raise RuntimeError(
                    "Database startup failed. Check DATABASE_URL or MYSQL_* settings, "
                    "confirm the database is reachable, and verify credentials and TLS "
                    "configuration before restarting."
                ) from error
    return app
