"""
Creates the initial admin account and default site settings.

Usage:
    python seed.py

Reads ADMIN_SEED_EMAIL / ADMIN_SEED_PASSWORD from the environment (.env).
Safe to re-run: it will not create a duplicate admin if one already exists
for that email, and won't touch existing site settings.
"""
import os
import sys

from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.extensions import db
from app.models import Admin, SiteSettings
from app.auth import hash_password


def main():
    email = os.environ.get("ADMIN_SEED_EMAIL", "").strip().lower()
    password = os.environ.get("ADMIN_SEED_PASSWORD", "")

    if not email or not password:
        print("ADMIN_SEED_EMAIL and ADMIN_SEED_PASSWORD must be set in your .env file.")
        sys.exit(1)

    if len(password) < 10:
        print("ADMIN_SEED_PASSWORD must be at least 10 characters. Choose a stronger password.")
        sys.exit(1)

    app = create_app()
    with app.app_context():
        db.create_all()

        existing = Admin.query.filter_by(email=email).first()
        if existing:
            print(f"An admin account for {email} already exists. No changes made.")
            print("To reset the password instead, run: python reset_admin_password.py")
        else:
            admin = Admin(email=email, password_hash=hash_password(password))
            db.session.add(admin)
            db.session.commit()
            print(f"Admin account created for {email}.")

        SiteSettings.get_solo()
        print("Site settings initialized.")
        print(f"\nAdmin panel URL: /{app.config['ADMIN_URL_PREFIX']}/login")


if __name__ == "__main__":
    main()
