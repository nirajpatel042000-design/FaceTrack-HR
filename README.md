# FaceTrack-HR

A face-recognition attendance and HR management system built with Flask.

Employees can check in/out with their face, administrators manage employees,
departments, attendance reports and leave requests, and every privileged action
is written to an audit log. Face encodings are computed and stored locally —
no biometric image data leaves the machine.

## Features

- **Face-recognition attendance** — capture samples, train a `face_recognition`
  encoding model, then check in/out from the webcam.
- **Employee management** — create, edit, deactivate and reactivate employees;
  assign departments; generate sequential employee codes.
- **Manual attendance** — administrators can mark check-in/check-out for any
  employee; employees can record their own.
- **Attendance reports** — filter by employee, department, date range or
  status and export to CSV, Excel or PDF.
- **Leave management** — employees request leave, administrators approve or
  reject it, balances are derived per leave type and year.
- **Role-based access control** — separate administrator and employee views.
- **Audit logging** — administrator actions are recorded with IP address.
- **Security** — password policy, account lockout after repeated failures,
  CSRF protection, secure cookies in production and typed login sessions.

## Tech stack

| Layer            | Technology                                  |
| ---------------- | ------------------------------------------- |
| Backend          | Python 3.10+, Flask 3                       |
| Database         | SQLite (development fallback) / MySQL 8     |
| ORM              | SQLAlchemy 2 + Flask-Migrate (Alembic)      |
| Face recognition | `face_recognition` + dlib + OpenCV           |
| Frontend         | Jinja2, Bootstrap 5, Bootstrap Icons        |
| Auth             | Flask-Login + Werkzeug password hashing     |
| Reports          | openpyxl (Excel), ReportLab (PDF)           |

## Requirements

- Python 3.10 or newer.
- A webcam on the machine that runs the Flask server (capture and recognition
  open a native OpenCV window).
- MySQL 8 for production. A local SQLite database is used automatically when
  no MySQL configuration is supplied.

### Face recognition dependencies

`face-recognition` depends on the source-only `dlib` package. On Windows this
project uses the prebuilt **`dlib-bin`** wheel, so no CMake or Visual C++ build
tools are required.

macOS/Linux install `dlib` from source and therefore need a C++ toolchain and
CMake:

```bash
# Debian/Ubuntu
sudo apt-get install build-essential cmake

# macOS
brew install cmake
```

## Quick start

### 1. Clone and create a virtual environment

```bash
git clone https://github.com/nirajpatel042000-design/FaceTrack-HR.git
cd FaceTrack-HR

python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
pip install face-recognition --no-deps
```

The second command is required because `face-recognition` declares a hard
dependency on `dlib`; on Windows the `dlib-bin` wheel is installed by the first
command instead. All other face-recognition dependencies (`numpy`, `Pillow`,
`Click`, `face-recognition-models`) are already covered by
`requirements.txt`.

### 3. Configure the environment (optional for local development)

Copy `.env.example` to `.env` and edit it. With no configuration the app uses
`instance/facetrack.db` (SQLite) and a development secret key.

```ini
FLASK_ENV=development
SECRET_KEY=replace-with-a-long-random-string

# MySQL (optional):
# DATABASE_URL=mysql+pymysql://facetrack:password@127.0.0.1:3306/facetrack?charset=utf8mb4
# or:
# DB_NAME=facetrack
# DB_USERNAME=facetrack
# DB_PASSWORD=password
# DB_HOST=127.0.0.1
# DB_PORT=3306
```

### 4. Create the database

```bash
flask db upgrade
```

### 5. Create an administrator

```bash
flask create-admin --username admin --email admin@example.com
```

You will be prompted for a password. The password policy requires at least
8 characters with uppercase, lowercase, digit and special characters.

For a quick demo with sample employees, departments, attendance and leave:

```bash
flask seed-demo
```

Demo credentials created by `seed-demo`:

| Role     | Username    | Password       |
| -------- | ----------- | -------------- |
| Admin    | `admin`     | `Demo@123`     |
| Employee | `EMP000001` | `Employee@123` |

Change these before exposing the application to anyone else.

### 6. Run the application

```bash
python run.py
# or: python manage.py
```

Open <http://localhost:5000>.

## Face recognition workflow

1. Sign in as an administrator and open **Employees**.
2. Add an employee, then click **Capture Face** on their profile or in the
   employee list. Look at the webcam; press <kbd>ESC</kbd> to stop early.
   Samples are stored as JPG crops in `instance/dataset/`.
3. Open **Face Recognition → Train Model**. The system computes a 128-dimension
   encoding for every usable sample and writes an atomic pickle model to
   `instance/trainer/encodings.pkl`.
4. Open **Face Check-in** to scan a face. The closest match under the configured
   tolerance is checked in, or checked out if already checked in today.
5. Retrain after adding new employees or replacing face samples.

Employees can only record their own face attendance. Administrators can record
attendance for any recognised employee (shared-terminal mode).

Useful settings:

| Variable               | Default | Meaning                                      |
| ---------------------- | ------- | -------------------------------------------- |
| `FACE_SAMPLE_COUNT`     | `100`   | Face samples captured per employee            |
| `FACE_MATCH_THRESHOLD`  | `0.5`   | Maximum face distance for a match (lower = stricter) |

## Database setup

### SQLite (default)

No setup needed. `flask db upgrade` creates `instance/facetrack.db`.

### MySQL 8

```sql
CREATE DATABASE facetrack CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'facetrack'@'localhost' IDENTIFIED BY 'your-password';
GRANT ALL PRIVILEGES ON facetrack.* TO 'facetrack'@'localhost';
FLUSH PRIVILEGES;
```

Set `DATABASE_URL` (or the `DB_*` variables) and run:

```bash
flask db upgrade
flask create-admin
```

Production startup validates that a MySQL URL and `SECRET_KEY` are configured:

```bash
export FLASK_ENV=production
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export DATABASE_URL="mysql+pymysql://facetrack:password@127.0.0.1:3306/facetrack?charset=utf8mb4"
```

## CLI reference

| Command                          | Description                                      |
| -------------------------------- | ------------------------------------------------ |
| `flask db upgrade`               | Apply database migrations                        |
| `flask create-admin`             | Create or reset an administrator                 |
| `flask seed-demo`                | Insert demo departments, employees and records   |
| `flask mark-absent`              | Mark active employees without a record as absent |
| `flask init-db`                  | Create tables without migrations (throwaway DB)  |
| `python set_employee_password.py EMP000001` | Reset an employee password            |
| `python manage.py mark-absent`   | Same as `flask mark-absent`                      |

## Application routes

### Authentication

| Method | Endpoint       | Description     |
| ------ | -------------- | --------------- |
| GET    | `/auth/login`  | Login form      |
| POST   | `/auth/login`  | Process login   |
| GET    | `/auth/logout` | Logout          |

### Employees (administrator only)

| Method | Endpoint                    | Description              |
| ------ | --------------------------- | ------------------------ |
| GET    | `/employee/`                | List employees           |
| GET    | `/employee/export`          | Export employees as CSV  |
| GET    | `/employee/add`             | Add form                 |
| POST   | `/employee/add`             | Create employee          |
| GET    | `/employee/<id>`            | Employee profile         |
| GET    | `/employee/edit/<id>`       | Edit form                |
| POST   | `/employee/edit/<id>`       | Update employee          |
| POST   | `/employee/delete/<id>`     | Deactivate employee      |
| POST   | `/employee/activate/<id>`   | Reactivate employee      |

### Attendance

| Method | Endpoint                    | Description                  |
| ------ | --------------------------- | ---------------------------- |
| GET    | `/attendance/`              | Attendance history           |
| GET    | `/attendance/employees`     | Daily attendance (admin)     |
| GET    | `/attendance/<id>`          | Attendance details           |
| GET    | `/attendance/report`        | Report + CSV/Excel/PDF export |
| POST   | `/attendance/check-in`      | Check in                     |
| POST   | `/attendance/check-out`     | Check out                    |

### Leave

| Method | Endpoint                  | Description              |
| ------ | ------------------------- | ------------------------ |
| GET    | `/leave/`                 | List leave requests      |
| GET    | `/leave/create`           | Leave request form       |
| POST   | `/leave/create`           | Submit leave request     |
| GET    | `/leave/<id>`             | Leave details            |
| POST   | `/leave/<id>/approve`     | Approve (admin)          |
| POST   | `/leave/<id>/reject`      | Reject (admin)           |
| POST   | `/leave/<id>/cancel`      | Cancel own pending leave |

### Face recognition

| Method | Endpoint                        | Description                     |
| ------ | ------------------------------- | ------------------------------- |
| GET    | `/face/`                        | Face admin dashboard (admin)    |
| POST   | `/face/train`                   | Train the encoding model        |
| POST   | `/face/capture/<employee_id>`   | Capture samples for an employee |
| GET    | `/face/recognize`               | Face attendance page            |
| POST   | `/face/recognize`               | Run a webcam scan               |

## Testing

```bash
pip install -r requirements-dev.txt
pip install face-recognition --no-deps
python -m pytest
```

The suite covers authentication and lockout, role-based access control,
employee CRUD, manual and face attendance helpers, leave workflow, exports and
face dataset/training utilities.

## Project structure

```
FaceTrack-HR/
├── app/
│   ├── __init__.py          # Application factory
│   ├── cli.py               # Flask CLI commands
│   ├── extensions.py        # Flask extensions
│   ├── auth/                # Login, lockout, decorators
│   ├── dashboard/           # Role-aware dashboard
│   ├── employee/            # Employee CRUD and CSV export
│   ├── attendance/          # Attendance service, routes, exports
│   ├── leave/               # Leave workflow and balances
│   ├── face/                # Capture, training and recognition
│   ├── models/              # SQLAlchemy models
│   ├── templates/           # Jinja2 templates
│   └── static/              # CSS, JS, Haar cascade
├── migrations/              # Alembic migrations
├── tests/                   # Pytest suite
├── instance/                # Runtime data (gitignored)
├── config.py                # Environment-aware configuration
├── run.py                   # Application entry point
├── manage.py                # Development runner
├── requirements.txt         # Runtime dependencies
├── requirements-dev.txt     # Test dependencies
└── backup.bat               # MySQL backup helper (Windows)
```

## Security notes

- Passwords are hashed with Werkzeug (PBKDF2-SHA256).
- Five failed logins lock an account for 15 minutes.
- CSRF tokens are required on every state-changing form.
- Production enables `Secure`, `HttpOnly` and `SameSite=Lax` cookies.
- Login sessions use typed identifiers (`admin:<id>` / `employee:<id>`) so an
  employee ID can never be loaded as an administrator.
- Face samples and encodings live under `instance/` and are never served
  directly by the web server.
- Deactivated employees cannot log in, check in, or be captured for faces.

## Production deployment

Do not use the Flask development server in production. Install a WSGI server:

```bash
# Linux / macOS
pip install gunicorn
gunicorn "app:create_app()" --bind 0.0.0.0:8000 --workers 2 --timeout 120

# Windows
pip install waitress
waitress-serve --listen=0.0.0.0:8000 "app:create_app()"
```

Run `flask db upgrade` during deployment and run `flask mark-absent` once per
day (cron or Task Scheduler) to create absent/on-leave placeholders.

## Backup

`backup.bat` creates a timestamped MySQL dump in `backups/` using the same
`DB_*` environment variables as the application:

```bat
set DB_NAME=facetrack
set DB_USERNAME=facetrack
set DB_PASSWORD=your-password
backup.bat
```

## License

Proprietary — internal use.
