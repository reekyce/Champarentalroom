
import sys
from pathlib import Path
import getpass

# Add backend directory to Python import path
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from run import app
from extensions import db
from app.models import Admin


def create_admin():
    print("\n=== CHAMPARENTALROOM ADMIN SETUP ===\n")

    username = input("Username: ").strip()
    email = input("Email: ").strip().lower()
    password = getpass.getpass("Password: ")
    confirm_password = getpass.getpass("Confirm password: ")

    if not username or not email or not password:
        print("Error: All fields are required.")
        return

    if password != confirm_password:
        print("Error: Passwords do not match.")
        return

    if len(password) < 8:
        print("Error: Password must contain at least 8 characters.")
        return

    with app.app_context():
        if Admin.query.filter_by(username=username).first():
            print("Error: Username already exists.")
            return

        if Admin.query.filter_by(email=email).first():
            print("Error: Email already exists.")
            return

        admin = Admin(
            username=username,
            email=email,
            role="admin",
            is_active=True
        )

        admin.set_password(password)

        db.session.add(admin)
        db.session.commit()

        print("\nAdmin account created successfully!")
        print(f"Username: {admin.username}")
        print(f"Email: {admin.email}")


if __name__ == "__main__":
    create_admin()
