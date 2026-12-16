from functools import wraps

from flask import abort
from flask_login import current_user, login_required

from app.extensions import db
from app.models import Scan


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def get_authorized_scan(scan_id: int) -> Scan:
    scan = db.session.get(Scan, scan_id)
    if scan is None:
        abort(404)
    if scan.user_id != current_user.id and not current_user.is_admin:
        abort(403)
    return scan
