"""
Read-only diagnostic: lists every admin account's email (no password data).

Usage:
    python list_admins.py
"""
from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.models import Admin


def main():
    app = create_app()
    with app.app_context():
        admins = Admin.query.all()
        if not admins:
            print("No admin accounts exist in this database at all.")
            return
        print(f"Found {len(admins)} admin account(s):")
        for admin in admins:
            print(f"  id={admin.id!r} email={admin.email!r}")


if __name__ == "__main__":
    main()
