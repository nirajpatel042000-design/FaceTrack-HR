# FaceTrack-HR — Project Status

This file tracks the hardening work that was carried out to bring the project
from a partially working prototype to a runnable, production-style Flask
application.

## Status: ✅ Complete

- **104 automated tests pass** (`python -m pytest`).
- **Database migrations are clean** — a single initial migration applies on a
  fresh SQLite database, `flask db migrate` reports *No changes in schema
  detected*, and `flask db upgrade --sql` emits valid MySQL 8 DDL.
- **Face recognition is wired end to end** using `face_recognition` encodings
  (capture → train → recognize), with `dlib-bin` on Windows.

## What was fixed

### Configuration & startup
- [x] Replaced broken/duplicated configuration with a single environment-aware
      `config.py`: `DATABASE_URL` → `DB_*` MySQL → SQLite fallback.
- [x] Added production validation (requires MySQL URL + `SECRET_KEY`).
- [x] Removed stray template `.py` files and a duplicate settings model.
- [x] Added `app/cli.py` with `init-db`, `seed-demo`, `create-admin` and
      `mark-absent` commands.

### Database & models
- [x] Regenerated a single clean initial Alembic migration
      (`9bb0224e512c_initial_schema.py`).
- [x] Added foreign-key cascade rules and check/uniqueness constraints.
- [x] Fixed a hidden bug where `is_active` was a Python property rather than a
      mapped column, so `filter_by(is_active=True)` silently matched nothing.
      `is_active` is now a real column on `Admin` and `Employee`.
- [x] Replaced naive/aware datetime mixing with shared naive-UTC helpers
      (`app/utils/datetime.py`).
- [x] Added unique constraints for one attendance row per employee per day and
      one leave balance per employee/type/year.

### Authentication & security
- [x] Typed login sessions (`admin:<id>` / `employee:<id>`) so an employee ID
      can never be loaded as an administrator.
- [x] Account lockout after five failed attempts (15 minutes).
- [x] Safe post-login redirect handling (blocks open redirects).
- [x] Flash messages now render on authentication pages.
- [x] CSRF protection, secure production cookies and a password policy.

### Attendance
- [x] Fixed the check-in `NameError` and duplicate-check-in handling.
- [x] Fixed the `is_active` filtering bug in mark-absent.
- [x] Added leave-aware absent placeholders (approved leave → `On Leave`).
- [x] Admin can record attendance for any employee; employees only their own.
- [x] CSV, Excel (openpyxl) and PDF (ReportLab) report exports.

### Face recognition
- [x] Replaced OpenCV LBPH with `face_recognition` 128-dimension encodings.
      Haar cascade is still used for capture/cropping.
- [x] Atomic model writes (temp file → validate → replace) in
      `app/face/trainer.py`.
- [x] Path handling via `Path(app.instance_path)` instead of relative paths.
- [x] Shared-terminal attendance model: admins may record any recognised
      employee, employees only themselves.
- [x] Training skips unusable samples and reports stats.

### Leave
- [x] `Leave.total_days` property keeps business logic out of templates.
- [x] Overlap detection, max 30-day limit, balance checks per leave type/year.
- [x] Pending-only approve/reject, own-only cancel/view permissions.

### Quality & tooling
- [x] Full pytest suite (`tests/`) covering auth, access control, employees,
      attendance, leave, face utilities and shared helpers.
- [x] `requirements.txt` (runtime, with Windows `dlib-bin`), 
      `requirements-dev.txt`, `pytest.ini` and `.env.example`.
- [x] Rewritten `README.md` with setup, face workflow, routes, deployment and
      security notes.
- [x] Rewritten `create_admin.py`, `set_employee_password.py`, `manage.py` and
      `backup.bat`.
- [x] Removed tracked Python/test caches; `.gitignore` covers caches, instance
      data, backups and build artefacts.

## Known environment notes

- On Windows, `dlib-bin` provides the `dlib` module, but `face-recognition`
  metadata still declares `dlib` as a dependency. Install it with
  `pip install face-recognition --no-deps` after installing
  `requirements.txt`. This is documented in the README. `pip check` will warn
  about this by design.
- `face_recognition_models` imports the deprecated `pkg_resources` API, so
  `setuptools<81` is pinned.

## Live MySQL verification ✅

Validated against a local MySQL 8.0.33 server (production configuration):

- [x] `flask db upgrade` applies the initial migration and creates all tables.
- [x] `flask seed-demo` inserts demo departments, employees, attendance and
      leave records.
- [x] Schema inspection confirms the `attendance_method` column is
      `enum('Manual','Face Recognition')` and constraints/indexes are present.
- [x] Full HTTP smoke test with secure cookies and CSRF enabled: administrator
      login → dashboard → employee list → attendance report all return `200`.

## Optional follow-ups

- [ ] Wire `flask mark-absent` into a daily scheduler in deployment.
- [ ] Add CI (GitHub Actions) to run the pytest suite on push.
