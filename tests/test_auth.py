from app.extensions import db
from app.models import User


def test_register_hashes_password_and_can_login(client, app):
    response = client.post(
        "/auth/register",
        data={
            "name": "A Student",
            "email": "student@example.com",
            "password": "secure-password-123",
            "confirm_password": "secure-password-123",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Good to see you" in response.data
    with app.app_context():
        user = User.query.filter_by(email="student@example.com").one()
        assert user.password_hash != "secure-password-123"
        assert user.check_password("secure-password-123")
        assert user.role == "user"

    client.post("/auth/logout")
    login_response = client.post(
        "/auth/login",
        data={"email": "student@example.com", "password": "secure-password-123"},
        follow_redirects=True,
    )
    assert login_response.status_code == 200
    assert b"Good to see you" in login_response.data


def test_registration_rejects_short_password(client, app):
    response = client.post(
        "/auth/register",
        data={
            "name": "A Student",
            "email": "student@example.com",
            "password": "short",
            "confirm_password": "short",
        },
    )
    assert response.status_code == 200
    assert b"at least 10 characters" in response.data
    with app.app_context():
        assert User.query.count() == 0


def test_admin_routes_require_admin(client, app):
    client.post(
        "/auth/register",
        data={
            "name": "Regular User",
            "email": "user@example.com",
            "password": "secure-password-123",
            "confirm_password": "secure-password-123",
        },
    )
    assert client.get("/admin/").status_code == 403


def test_admin_can_render_dashboard_and_disable_user(client, app):
    client.post(
        "/auth/register",
        data={
            "name": "Regular User",
            "email": "user@example.com",
            "password": "secure-password-123",
            "confirm_password": "secure-password-123",
        },
    )
    client.post("/auth/logout")
    with app.app_context():
        admin = User(name="System Admin", email="admin@example.com", role="admin")
        admin.set_password("admin-password-123")
        db.session.add(admin)
        db.session.commit()

    client.post("/auth/login", data={"email": "admin@example.com", "password": "admin-password-123"})
    dashboard = client.get("/admin/")
    assert dashboard.status_code == 200
    assert b"Administrator dashboard" in dashboard.data
    toggle = client.post("/admin/users/1/toggle", follow_redirects=True)
    assert toggle.status_code == 200
    with app.app_context():
        assert User.query.filter_by(email="user@example.com").one().is_active is False
