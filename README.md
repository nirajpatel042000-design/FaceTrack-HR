# FaceTrack-HR

Face Recognition-based Employee Attendance & HR Management System.

## Features

- **Face Recognition Attendance** — Real-time employee check-in/out using facial recognition
- **Employee Management** — Full CRUD operations with department assignment
- **Leave Management** — Employee leave requests with admin approval workflow
- **Attendance Reports** — Detailed attendance records with filtering
- **Dashboard** — Visual overview with attendance/leave statistics
- **Role-based Access** — Separate Admin and Employee dashboards

## Tech Stack

| Layer        | Technology                      |
| ------------ | ------------------------------- |
| Backend      | Python 3.10+, Flask 3.0         |
| Database     | SQLite (dev) / MySQL 8 (prod)   |
| ORM          | SQLAlchemy 2.0 + Flask-Migrate |
| Face Recognition | OpenCV + face_recognition   |
| Frontend     | Bootstrap 5 + Bootstrap Icons   |
| Auth         | Flask-Login + Werkzeug Security |
| Templates    | Jinja2                          |

## Quick Start

### 1. Clone and Setup

```bash
git clone <repo-url>
cd FaceTrack-HR
python -m venv venv
venv\Scripts\activate      # Windows
pip install -r requirements.txt
```

### 2. Environment Variables (Optional)

Create a `.env` file in the project root:

```ini
FLASK_ENV=development
SECRET_KEY=your-secure-random-key-here
FLASK_DEBUG=1
DATABASE_URL=sqlite:///instance/facetrack.db
# MySQL example:
# DATABASE_URL=mysql+pymysql://user:pass@localhost/facetrack_hr
```

### 3. Database Setup

```bash
flask db upgrade          # Apply existing migrations
# OR for a fresh database:
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```

### 4. Create Admin Account

```bash
python create_admin.py
# Follow the prompts to create an admin user
```

### 5. Run the Application

```bash
python run.py
# Development: http://localhost:5000
# Access via browser
```

## Security Features

- **Password Policy**: Minimum 8 characters, uppercase, lowercase, digit, special char
- **Login Rate Limiting**: Account locks for 15 minutes after 5 failed attempts
- **CSRF Protection**: Enabled on all forms
- **Face Dataset**: Stored in `instance/dataset/` (outside `static/`)
- **Upload Validation**: Only JPG/PNG allowed, max 5MB
- **Error Pages**: Custom 404, 403, 500 pages
- **Audit Logging**: All admin actions tracked in `audit_logs` table
- **Config Split**: Development, Testing, and Production configurations

## Project Structure

```
FaceTrack-HR/
├── app/
│   ├── __init__.py          # App factory
│   ├── extensions.py         # Flask extensions init
│   ├── auth/                 # Authentication (login, register)
│   ├── dashboard/            # Dashboard views
│   ├── employee/             # Employee management
│   ├── attendance/           # Attendance tracking
│   ├── leave/                # Leave management
│   ├── face/                 # Face recognition engine
│   ├── models/               # SQLAlchemy models
│   ├── templates/            # Jinja2 templates
│   └── static/               # CSS, JS, images
├── migrations/               # Alembic database migrations
├── instance/                 # Runtime data (DB, datasets)
├── tests/                    # Unit tests
├── config.py                 # Configuration classes
├── run.py                    # Application entry point
├── manage.py                 # CLI management commands
├── backup.bat                # Database backup script
└── requirements.txt          # Python dependencies
```

## API Endpoints

### Authentication
| Method | Endpoint       | Description        |
| ------ | -------------- | ------------------ |
| GET    | `/auth/login`  | Login form         |
| POST   | `/auth/login`  | Process login      |
| GET    | `/auth/logout` | Logout             |

### Employees (Admin only)
| Method | Endpoint                       | Description       |
| ------ | ------------------------------ | ----------------- |
| GET    | `/employee/`                   | List employees    |
| GET    | `/employee/add`                | Add form          |
| POST   | `/employee/add`                | Create employee   |
| GET    | `/employee/edit/<id>`          | Edit form         |
| POST   | `/employee/edit/<id>`          | Update employee   |
| GET    | `/employee/<id>`               | Employee details  |
| POST   | `/employee/delete/<id>`        | Delete employee   |

### Leave Management
| Method | Endpoint                       | Description        |
| ------ | ------------------------------ | ------------------ |
| GET    | `/leave/`                      | List leaves        |
| GET    | `/leave/create`                | Create form        |
| POST   | `/leave/create`                | Submit leave       |
| GET    | `/leave/<id>`                  | Leave details      |
| POST   | `/leave/<id>/approve`          | Approve (admin)    |
| POST   | `/leave/<id>/reject`           | Reject (admin)     |
| POST   | `/leave/<id>/cancel`           | Cancel (employee)  |

### Attendance
| Method | Endpoint                       | Description            |
| ------ | ------------------------------ | ---------------------- |
| GET    | `/attendance/`                 | Attendance list        |
| GET    | `/attendance/employees`        | Employee attendance    |
| GET    | `/attendance/details/<id>`     | Attendance details     |
| GET    | `/attendance/report`           | Attendance report      |

### Face Recognition
| Method | Endpoint                       | Description                |
| ------ | ------------------------------ | -------------------------- |
| GET    | `/face/capture/<employee_id>`  | Face capture page          |
| POST   | `/face/capture/<employee_id>`  | Capture face data          |
| GET    | `/face/recognize`              | Face recognition page      |
| POST   | `/face/recognize`              | Process recognition        |
| POST   | `/face/train`                  | Retrain recognition model  |

## Database Backup

Run `backup.bat` to create a MySQL dump in the `backups/` directory:

```bash
.\backup.bat
```

## Testing

```bash
python -m pytest tests/ -v
```

## License

Proprietary — Internal use.
