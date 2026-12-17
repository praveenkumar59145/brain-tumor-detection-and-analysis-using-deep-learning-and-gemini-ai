# Brain Tumor Detection and Analysis Using Deep Learning and Gemini AI

NeuroScan is a B.Tech academic web application prototype for securely uploading brain MRI images and displaying AI-assisted image observations. The analysis is produced by Google's Gemini vision API. **It is not a medical diagnostic device, is not clinically validated, and must not be used to make care or treatment decisions.**

> **Model distinction:** This project does not train, load, or run a CNN. Gemini is a multimodal generative AI service that receives an image and returns text observations. It is not a CNN prediction and does not provide a clinically confirmed tumor classification.

## Features

- User registration, login/logout, password hashing, role checks, CSRF protection, secure Flask sessions.
- Admin creation through a protected CLI command; administrator user management, scan statistics, and system-wide record review.
- JPG/JPEG/PNG validation using file extension, MIME type, Pillow, and OpenCV; 10 MB limit; UUID-based private storage.
- Gemini image analysis via the official `google-genai` Python SDK, server-side API key, structured JSON validation, API error handling, and model selection through configuration.
- Per-user private history, filtering, report detail views, ownership-enforced image delivery, and secure record deletion.
- Downloadable PDF reports with generated observations and explicit medical/AI disclaimers.
- MySQL schema plus SQLAlchemy automatic table setup, and tests using SQLite and mocked Gemini responses.
- Responsive Bootstrap 5 interface with upload preview, loading state, and clear research-prototype notices.

## Architecture

```text
Browser (Bootstrap / HTML / CSS / JS)
        │ HTTPS recommended; CSRF-protected form posts
        ▼
Flask application factory ─── Flask-Login / session auth / access checks
        ├── routes/auth.py       registration, login, logout
        ├── routes/main.py       dashboard, upload, history, reports
        ├── routes/admin.py      admin statistics and user management
        ├── services/image_validation.py  Pillow + OpenCV validation
        ├── services/gemini.py   Google Gemini Vision API adapter
        ├── services/pdf_report.py         PDF generation
        └── SQLAlchemy models ──────────── MySQL (users, scans, analysis_reports)
                    │
                    └── private instance/uploads/ (unique stored image names)
```

### Request workflow

1. A user registers or signs in. Registration always creates a regular user; admin accounts are created only with the CLI.
2. The signed-in user uploads a JPG/JPEG/PNG (up to 10 MB). The server checks its extension, declared MIME type, decoded image format and dimensions; it does not trust the browser's `accept` attribute.
3. The server stores the image under a random UUID filename and sends the image bytes to Google's Gemini API using the server-side `GEMINI_API_KEY`. The prompt requests cautious, structured text and prohibits diagnostic certainty or treatment instructions.
4. The response is parsed and validated for all required fields. The server replaces the model-provided disclaimer with the application's fixed disclaimer, and only then saves the scan and report in MySQL.
5. The user can view the protected image and report, download a PDF, filter their history, or delete their record. Administrators may review system records; non-admin users cannot access other users' images or reports.

The uploaded image is sent to Google for model processing. Do not upload identifiable or sensitive patient data unless you have authorization and have reviewed applicable institutional, privacy, and provider requirements. API availability, model behavior, and retention are governed by Google's current Gemini API terms and configuration.

## Project layout

```text
app/
  __init__.py
  extensions.py
  models/
  routes/
  services/
  templates/
  static/css/
  static/js/
  utils/
database/schema.sql
tests/
uploads/                 private runtime image storage; excluded from Git
reports/                 report workspace; generated PDFs stream to the user
run.py
requirements.txt
.env.example
.gitignore
```

## Setup on Windows PowerShell

Requirements: Python 3.12, MySQL 8+, and a Gemini API key for live analysis. The `.python-version` file pins deployments to Python 3.12, which is supported by Vercel and compatible with the project's pinned native packages.
The `py` launcher is optional. These commands use `python` directly and work when the Python launcher is unavailable.

### 1. Create a MySQL database and user

Open a MySQL client as an administrator and run `database/schema.sql`, then create a least-privilege app account and grant it access to `brain_tumor_db`. Example (replace the password):

```sql
CREATE USER 'brain_app'@'localhost' IDENTIFIED BY 'use-a-unique-strong-password';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES
ON brain_tumor_db.* TO 'brain_app'@'localhost';
FLUSH PRIVILEGES;
```

`AUTO_CREATE_DB=1` creates or updates application tables on startup, but the MySQL database itself must exist first. For a fresh dev database, the SQL file creates the database and all three tables.

### 2. Create and activate a virtual environment

From the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, use `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` for the current terminal, or run `.venv\Scripts\python.exe` directly.

### 3. Configure environment variables

```powershell
Copy-Item .env.example .env
notepad .env
```

Set a long random `SECRET_KEY`, `GEMINI_API_KEY`, and MySQL credentials. For local MySQL80, configure the complete `MYSQL_*` values for `localhost`; local development prefers them when present, even if a stale `DATABASE_URL` exists. To use a URL locally, omit the `MYSQL_*` configuration:

```text
DATABASE_URL=mysql+pymysql://brain_app:URL_ENCODED_PASSWORD@localhost:3306/brain_tumor_db?charset=utf8mb4
```

URL-encode any special characters in a password used inside `DATABASE_URL`. Keep `.env` private; it is ignored by Git. Set `SESSION_COOKIE_SECURE=1` when serving over HTTPS. Do not use Flask's development server in production.

### 4. Create an administrator

```powershell
$env:FLASK_APP = "run.py"
python -m flask create-admin
```

Follow the prompts. Public registration cannot create administrator accounts.

### 5. Start the application

```powershell
python run.py
```

Open <http://127.0.0.1:5000>. To enable Flask debug mode only for local development, set `FLASK_DEBUG=1`; keep it disabled for any shared or deployed environment.

## Deploying with Aiven MySQL on Render

Render does not receive the local `.env` file because it is excluded from Git. In the Render web service's **Environment** settings, set `DATABASE_URL` to the Aiven MySQL URL, `AUTO_CREATE_DB=1`, `SESSION_COOKIE_SECURE=1`, `SECRET_KEY`, and `GEMINI_API_KEY`. Render prefers a valid MySQL `DATABASE_URL`; if that URL is SQLite, complete `MYSQL_*` settings are used instead. Alternatively, set all of `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE`. For certificate verification, add Aiven's CA certificate under **Environment → Secret Files** (for example, `ca.pem`) and set `DATABASE_SSL_CA=/etc/secrets/ca.pem`. The app adapts Aiven's `mysql://` URL to PyMySQL and honors `ssl-mode=REQUIRED`. Set the Render **Build Command** to `pip install -r requirements.txt` and **Start Command** to `gunicorn --bind 0.0.0.0:$PORT run:app`. Render supplies `PORT`; do not hardcode it. The app rejects SQLite URLs and missing MySQL configuration outside tests. Keep the URL and certificate private and redeploy after saving the environment settings.

## Deploying on Vercel

Vercel uses `pyproject.toml` to load the existing `run:app` WSGI entrypoint, and `.python-version` selects Python 3.12. Set `DATABASE_URL`, `DATABASE_SSL_CA` (the CA PEM contents), `SECRET_KEY`, `GEMINI_API_KEY`, `AUTO_CREATE_DB=1`, and `SESSION_COOKIE_SECURE=1` in Vercel's project environment settings. Vercel does not use this repository's local `.env`.

Vercel's function filesystem is read-only except for temporary `/tmp` storage. The app uses `/tmp` for its instance, upload, and report folders there so startup and an upload request can write files. Those files are instance-local and ephemeral: image viewing after later requests, scan history across instances, and durable uploads are not guaranteed. Use object storage (for example, Vercel Blob) for durable MRI files before relying on those features in production. Database records remain in Aiven MySQL; PDF reports are generated in memory.

Vercel's default function request and response size limits are 4.5 MB, while this app permits MRI uploads up to 10 MB. With the default limit, uploads above roughly 4 MB can be rejected before reaching Flask, and generated PDFs above 4.5 MB cannot be returned. For default-limit deployments, set `MAX_UPLOAD_BYTES=4194304`. Vercel documents a 20 MiB request-body beta requiring Fluid Compute, a 4 GB function memory setting on Pro/Enterprise, and `VERCEL_SUPPORT_LARGE_REQUEST_BODY=1`; for larger durable uploads, a direct browser-to-Blob flow is needed and is not implemented here.

## Troubleshooting MySQL access denied

The MySQL error `(1045, "Access denied for user 'brain_app'@'localhost' (using password: NO)")` means the application has no password from `.env`.

1. Create the account and database using `database/schema.sql` or MySQL Administrator.
2. Set the exact account password in `.env`, for example `MYSQL_PASSWORD=your-password`.
3. If `DATABASE_URL` is set, update or clear it because `DATABASE_URL` takes precedence over `MYSQL_*`.
4. Restart the Flask process after changing `.env`.

PowerShell can create a virtual environment with `python -m venv .venv` even if `py` is not installed.

## Run tests

The test suite uses a temporary SQLite database and mocked Gemini calls; it does not need MySQL or a real API key.

```powershell
python -m pytest -q
```

Tests cover password hashing and login, authorization, upload validation, record/report persistence and deletion, ownership isolation, PDF output, Gemini JSON validation, missing configuration, and the mocked official SDK client call.

## Configuration reference

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Flask session signing and CSRF secret. Set a high-entropy secret. |
| `GEMINI_API_KEY` | Server-only API credential. Never put this in HTML or JavaScript. |
| `GEMINI_MODEL` | Gemini model identifier; defaults to `gemini-3.5-flash-lite`. Change if model availability changes. |
| `DATABASE_URL` | MySQL connection string; Render prefers it, while local development prefers complete `MYSQL_*` values. SQLite is rejected outside tests unless complete MySQL settings are available. |
| `DATABASE_SSL_CA` | Optional path to the MySQL TLS CA certificate; on Render, use the mounted secret-file path. |
| `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD` | MySQL connection settings. |
| `UPLOAD_FOLDER`, `REPORT_FOLDER` | Private runtime storage folders. Defaults are the project-level `uploads/` and `reports/` directories, neither of which is a Flask static folder. |
| `MAX_UPLOAD_BYTES` | Maximum uploaded image size in bytes; defaults to 10 MiB. Flask adds a small allowance for multipart form overhead. |
| `AUTO_CREATE_DB` | Create missing SQLAlchemy tables at app startup (`1` by default). |
| `SESSION_COOKIE_SECURE` | Set to `1` when the app is served over HTTPS. |

## Safety and known limitations

- This app returns Gemini-generated text only. It does not contain a CNN, medical segmentation model, radiologist workflow, or clinical validation.
- The result field `tumor_detected` is an AI-generated indication, not a medical finding. `yes`, `no`, and `uncertain` must not be interpreted as diagnostic certainty.
- MRI interpretation depends on modality, sequence, orientation, image quality, and clinical context that a single image may not provide. Image-only analysis can be wrong or incomplete.
- A qualified radiologist/clinician must interpret medical images. Never use this prototype to diagnose, triage, or determine treatment.
- The app has no patient-consent management, audit/compliance certification, data-retention policy automation, DICOM support, production deployment hardening, or rate limiting. Add these and complete institutional/privacy/security review before any real-world use.
- Google Gemini API access, quota, supported model names, data handling, and billing depend on current provider terms. API errors are shown to the user without exposing credentials.
- This academic implementation uses `db.create_all()` for automatic setup; use a migration system and controlled schema migration process for production.
