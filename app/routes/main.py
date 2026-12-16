import logging
import uuid
from pathlib import Path

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, send_file, send_from_directory, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models import AnalysisReport, Scan
from app.services.gemini import DISCLAIMER, GeminiError, analyze_mri
from app.services.image_validation import InvalidImage, validate_image
from app.services.pdf_report import create_pdf_report
from app.utils.access import get_authorized_scan

main_bp = Blueprint("main", __name__)
logger = logging.getLogger(__name__)


@main_bp.get("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return render_template("landing.html")


@main_bp.get("/dashboard")
@login_required
def dashboard():
    recent_scans = Scan.query.filter_by(user_id=current_user.id).order_by(Scan.created_at.desc()).limit(5).all()
    total_scans = Scan.query.filter_by(user_id=current_user.id).count()
    return render_template("dashboard.html", recent_scans=recent_scans, total_scans=total_scans)


@main_bp.route("/scans/new", methods=["GET", "POST"])
@login_required
def upload_scan():
    if request.method == "POST":
        uploaded = request.files.get("image")
        if not uploaded or not uploaded.filename:
            flash("Choose an MRI image to upload.", "danger")
            return render_template("upload.html"), 400
        max_upload_bytes = current_app.config["MAX_UPLOAD_BYTES"]
        image_bytes = uploaded.read(max_upload_bytes + 1)
        if len(image_bytes) > max_upload_bytes:
            flash("The uploaded image must be 10 MB or smaller.", "danger")
            return render_template("upload.html"), 413
        try:
            mime_type, width, height = validate_image(image_bytes, uploaded.filename, uploaded.mimetype)
        except InvalidImage as error:
            flash(str(error), "danger")
            return render_template("upload.html"), 400

        stored_filename = f"{uuid.uuid4().hex}.{'png' if mime_type == 'image/png' else 'jpg'}"
        image_path = Path(current_app.config["UPLOAD_FOLDER"]) / stored_filename
        image_path.write_bytes(image_bytes)
        try:
            result = analyze_mri(
                image_bytes=image_bytes,
                mime_type=mime_type,
                api_key=current_app.config["GEMINI_API_KEY"],
                model_name=current_app.config["GEMINI_MODEL"],
            )
        except GeminiError as error:
            if image_path.exists():
                image_path.unlink()
            logger.warning("MRI analysis did not complete: %s", error)
            flash(str(error), "danger")
            return render_template("upload.html"), 503

        try:
            scan = Scan(
                user_id=current_user.id,
                original_filename=Path(uploaded.filename).name[:255],
                stored_filename=stored_filename,
                mime_type=mime_type,
                image_width=width,
                image_height=height,
            )
            scan.report = AnalysisReport(
                tumor_detected=result["tumor_detected"],
                possible_tumor_type=result["possible_tumor_type"],
                observations=result["observations"],
                confidence_or_uncertainty=result["confidence_or_uncertainty"],
                recommendation=result["recommendation"],
                disclaimer=DISCLAIMER,
            )
            db.session.add(scan)
            db.session.commit()
        except Exception:
            db.session.rollback()
            if image_path.exists():
                image_path.unlink()
            logger.exception("Could not save MRI analysis")
            flash("The analysis completed, but the report could not be saved. Please contact the administrator.", "danger")
            return render_template("upload.html"), 500
        flash("Analysis completed. This AI-assisted output is not a diagnosis.", "success")
        return redirect(url_for("main.scan_detail", scan_id=scan.id))
    return render_template("upload.html")


@main_bp.get("/history")
@login_required
def history():
    query = Scan.query.filter_by(user_id=current_user.id)
    search = request.args.get("q", "").strip()[:100]
    if search:
        query = query.filter(Scan.original_filename.ilike(f"%{search}%"))
    status = request.args.get("status", "")
    if status in {"yes", "no", "uncertain"}:
        query = query.join(AnalysisReport).filter(AnalysisReport.tumor_detected == status)
    scans = query.order_by(Scan.created_at.desc()).all()
    return render_template("history.html", scans=scans, search=search, status=status)


@main_bp.get("/scans/<int:scan_id>")
@login_required
def scan_detail(scan_id):
    scan = get_authorized_scan(scan_id)
    return render_template("result.html", scan=scan)


@main_bp.get("/scans/<int:scan_id>/image")
@login_required
def scan_image(scan_id):
    scan = get_authorized_scan(scan_id)
    response = send_from_directory(
        current_app.config["UPLOAD_FOLDER"], scan.stored_filename, mimetype=scan.mime_type, as_attachment=False
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "private, no-store"
    return response


@main_bp.get("/scans/<int:scan_id>/report.pdf")
@login_required
def download_report(scan_id):
    scan = get_authorized_scan(scan_id)
    if scan.report is None:
        abort(404)
    image_path = Path(current_app.config["UPLOAD_FOLDER"]) / scan.stored_filename
    pdf = create_pdf_report(scan, image_path if image_path.is_file() else None)
    return send_file(
        pdf,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"brain-mri-report-{scan.id}.pdf",
    )


@main_bp.post("/scans/<int:scan_id>/delete")
@login_required
def delete_scan(scan_id):
    scan = get_authorized_scan(scan_id)
    image_path = Path(current_app.config["UPLOAD_FOLDER"]) / scan.stored_filename
    if image_path.exists():
        image_path.unlink()
    db.session.delete(scan)
    db.session.commit()
    flash("The scan record was deleted.", "success")
    return redirect(url_for("admin.scans" if current_user.is_admin else "main.history"))
