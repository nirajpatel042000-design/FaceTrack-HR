from app import create_app
from app.extensions import db
from app.models import Admin

app = create_app()

with app.app_context():

    username = "admin"
    email = "admin@facetrackhr.com"
    password = "Demo@123"

    existing = Admin.query.filter_by(username=username).first()

    if existing:
        print("Admin already exists.")
    else:
        admin = Admin(
            username=username,
            email=email
        )

        admin.set_password(password)

        db.session.add(admin)
        db.session.commit()

        print("Admin created successfully!")
        print("Username:", username)
        print("Password:", password)