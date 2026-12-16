from io import BytesIO

from app.extensions import db
from app.models import AnalysisReport, Scan


SAMPLE_ANALYSIS = {
    "tumor_detected": "uncertain",
    "possible_tumor_type": "Undetermined",
    "observations": "An image-only observation for testing.",
    "confidence_or_uncertainty": "Low confidence; qualified review is required.",
    "recommendation": "Please consult a qualified radiologist.",
    "disclaimer": "This is not a diagnosis.",
}


def register(client, email="owner@example.com"):
    client.post(
        "/auth/register",
        data={
            "name": "Scan Owner",
            "email": email,
            "password": "secure-password-123",
            "confirm_password": "secure-password-123",
        },
    )


def test_upload_saves_owned_scan_and_downloadable_pdf(client, app, image_bytes, monkeypatch):
    register(client)
    monkeypatch.setattr("app.routes.main.analyze_mri", lambda **_kwargs: SAMPLE_ANALYSIS.copy())
    response = client.post(
        "/scans/new",
        data={"image": (BytesIO(image_bytes()), "mri.png", "image/png")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"AI-assisted observations" in response.data
    assert b"not a confirmed diagnosis" in response.data
    with app.app_context():
        scan = Scan.query.one()
        assert scan.original_filename == "mri.png"
        assert scan.report.observations == SAMPLE_ANALYSIS["observations"]
        scan_id = scan.id

    pdf_response = client.get(f"/scans/{scan_id}/report.pdf")
    assert pdf_response.status_code == 200
    assert pdf_response.mimetype == "application/pdf"
    assert pdf_response.data.startswith(b"%PDF")

    delete_response = client.post(f"/scans/{scan_id}/delete", follow_redirects=True)
    assert delete_response.status_code == 200
    with app.app_context():
        assert Scan.query.count() == 0
        assert AnalysisReport.query.count() == 0


def test_rejects_non_image_upload_without_calling_ai(client, image_bytes, monkeypatch):
    register(client)
    called = []
    monkeypatch.setattr("app.routes.main.analyze_mri", lambda **_kwargs: called.append(True))
    response = client.post(
        "/scans/new",
        data={"image": (BytesIO(b"not an image"), "mri.png", "image/png")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert b"not a valid image" in response.data
    assert called == []


def test_user_cannot_view_or_delete_another_users_scan(client, app, image_bytes, monkeypatch):
    register(client, "owner@example.com")
    monkeypatch.setattr("app.routes.main.analyze_mri", lambda **_kwargs: SAMPLE_ANALYSIS.copy())
    client.post(
        "/scans/new",
        data={"image": (BytesIO(image_bytes()), "mri.png", "image/png")},
        content_type="multipart/form-data",
    )
    client.post("/auth/logout")
    register(client, "other@example.com")
    with app.app_context():
        scan_id = Scan.query.one().id
    assert client.get(f"/scans/{scan_id}").status_code == 403
    assert client.post(f"/scans/{scan_id}/delete").status_code == 403
    with app.app_context():
        assert Scan.query.count() == 1
