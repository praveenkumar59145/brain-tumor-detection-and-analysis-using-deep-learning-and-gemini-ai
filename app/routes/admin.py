from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user

from app.extensions import db
from app.models import Scan, User
from app.utils.access import admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.get("/")
@admin_required
def dashboard():
    users = User.query.order_by(User.created_at.desc()).all()
    scans = Scan.query.order_by(Scan.created_at.desc()).limit(100).all()
    return render_template(
        "admin/dashboard.html",
        users=users,
        scans=scans,
        user_count=User.query.count(),
        scan_count=Scan.query.count(),
        report_count=Scan.query.join(Scan.report).count(),
    )


@admin_bp.post("/users/<int:user_id>/toggle")
@admin_required
def toggle_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)
    if user.id == current_user.id:
        flash("You cannot disable your own account.", "danger")
        return redirect(url_for("admin.dashboard"))
    if user.is_admin and user.is_active:
        active_admins = User.query.filter_by(role="admin", is_active=True).count()
        if active_admins <= 1:
            flash("The last active administrator cannot be disabled.", "danger")
            return redirect(url_for("admin.dashboard"))
    user.is_active = not user.is_active
    db.session.commit()
    flash(f"Account for {user.email} is now {'active' if user.is_active else 'disabled'}.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.get("/scans")
@admin_required
def scans():
    scans = Scan.query.order_by(Scan.created_at.desc()).all()
    return render_template("admin/scans.html", scans=scans)
