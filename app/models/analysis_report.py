from datetime import datetime, timezone

from app.extensions import db


class AnalysisReport(db.Model):
    __tablename__ = "analysis_reports"

    id = db.Column(db.Integer, primary_key=True)
    scan_id = db.Column(db.Integer, db.ForeignKey("scans.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    tumor_detected = db.Column(db.String(40), nullable=False)
    possible_tumor_type = db.Column(db.String(500), nullable=False)
    observations = db.Column(db.Text, nullable=False)
    confidence_or_uncertainty = db.Column(db.Text, nullable=False)
    recommendation = db.Column(db.Text, nullable=False)
    disclaimer = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    scan = db.relationship("Scan", back_populates="report")
