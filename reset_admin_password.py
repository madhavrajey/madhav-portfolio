"""
Securely reset an admin account's password from the command line.

Usage:
    python reset_admin_password.py you@example.com

You will be prompted for the new password (input is hidden via getpass).
Use this if you're locked out or want to rotate credentials without going
through the Settings page in the admin panel.
"""
import sys
import getpass

from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.extensions import db
from app.models import Admin
from app.auth import hash_password


def main():
    if len(sys.argv) != 2:
        print("Usage: python reset_admin_password.py you@example.com")
        sys.exit(1)

    email = sys.argv[1].strip().lower()

    app = create_app()
    with app.app_context():
        admin = Admin.query.filter_by(email=email).first()
        if not admin:
            print(f"No admin account found for {email}.")
            sys.exit(1)

        password = getpass.getpass("New password (min 10 characters): ")
        confirm = getpass.getpass("Confirm new password: ")

        if password != confirm:
            print("Passwords do not match.")
            sys.exit(1)
        if len(password) < 10:
            print("Password must be at least 10 characters.")
            sys.exit(1)

        admin.password_hash = hash_password(password)
        admin.failed_login_attempts = 0
        admin.locked_until = None
        db.session.commit()
        print(f"Password updated for {email}.")


if __name__ == "__main__":
    main()
