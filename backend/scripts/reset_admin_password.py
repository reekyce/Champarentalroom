
import sys
from pathlib import Path
import getpass

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from run import app
from extensions import db
from app.models import Admin


def reset_password():
    with app.app_context():
        username = input("Admin username: ").strip()
        admin = Admin.query.filter_by(username=username).first()

        if not admin:
            print("Admin account not found.")
            return

        password = getpass.getpass("New password: ")
        confirm = getpass.getpass("Confirm new password: ")

        if len(password) < 12:
            print("Password must be at least 12 characters.")
            return

        if password != confirm:
            print("Passwords do not match.")
            return

        admin.set_password(password)
        db.session.commit()

        print("Admin password updated successfully.")


if __name__ == "__main__":
    reset_password()
