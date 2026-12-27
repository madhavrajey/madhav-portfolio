"""
Authentication utilities for the admin panel.

Security notes
---------------
- Passwords are hashed with Argon2id (argon2-cffi). Plaintext passwords are
  never stored or logged.
- Sessions are Flask's signed, HTTP-only, SameSite=Lax server-side-verified
  cookie sessions (not JWTs in localStorage, which would be readable by JS
  and vulnerable to XSS token theft).
- Every admin route re-checks `session["admin_id"]` server-side via the
  `admin_required` decorator — the frontend never "hides" a route as its
  only protection.
- Failed logins increment a per-account counter and temporarily lock the
  account after repeated failures, independent of the IP-based rate limit
  applied at the route level, to blunt distributed brute-force attempts.
- Login errors are intentionally generic ("Invalid email or password") so
  the response never reveals whether a given email exists.
"""
import hashlib
import secrets
from datetime import timedelta, timezone
from functools import wraps

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHash
from flask import session, redirect, url_for, request, current_app, abort

from app.extensions import db
from app.models import Admin, utcnow

_ph = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15
MIN_PASSWORD_LENGTH = 10
RESET_TOKEN_TTL_MINUTES = 30


def hash_password(plain_password: str) -> str:
    return _ph.hash(plain_password)


def verify_password(stored_hash: str, plain_password: str) -> bool:
    try:
        _ph.verify(stored_hash, plain_password)
        return True
    except (VerifyMismatchError, InvalidHash):
        return False
    except Exception:
        return False


def attempt_login(email: str, password: str) -> tuple[bool, str]:
    """Returns (success, generic_message). Handles lockout + counters."""
    email = (email or "").strip().lower()
    admin = Admin.query.filter_by(email=email).first()

    generic_error = "Invalid email or password."
    locked_error = "Too many failed attempts. Please try again later."

    if admin and admin.is_locked():
        return False, locked_error

    if not admin:
        # Do the hash work anyway with a dummy hash so response timing
        # doesn't reveal whether the email exists (timing side-channel).
        _ph.hash(password or "x")
        return False, generic_error

    if verify_password(admin.password_hash, password):
        admin.failed_login_attempts = 0
        admin.locked_until = None
        admin.last_login_at = utcnow()
        db.session.commit()

        session.clear()
        session.permanent = True
        session["admin_id"] = admin.id
        session["admin_email"] = admin.email
        return True, "OK"

    admin.failed_login_attempts = (admin.failed_login_attempts or 0) + 1
    if admin.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
        admin.locked_until = utcnow() + timedelta(minutes=LOCKOUT_MINUTES)
        admin.failed_login_attempts = 0
        db.session.commit()
        return False, locked_error

    db.session.commit()
    return False, generic_error


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def start_password_reset(email: str) -> str | None:
    """Issues a fresh reset token for this email, if an account exists.

    Returns the raw token (to put in the emailed link) or None. Callers
    must show the same generic response either way, so this form can't be
    used to discover which emails have an admin account.
    """
    email = (email or "").strip().lower()
    admin = Admin.query.filter_by(email=email).first()
    if not admin:
        return None

    raw_token = secrets.token_urlsafe(32)
    admin.reset_token_hash = _hash_token(raw_token)
    admin.reset_token_expires_at = utcnow() + timedelta(minutes=RESET_TOKEN_TTL_MINUTES)
    db.session.commit()
    return raw_token


def verify_reset_token(raw_token: str) -> Admin | None:
    """Returns the Admin a still-valid reset token belongs to, else None."""
    if not raw_token:
        return None

    admin = Admin.query.filter_by(reset_token_hash=_hash_token(raw_token)).first()
    if not admin or not admin.reset_token_expires_at:
        return None

    expires_at = admin.reset_token_expires_at
    # Same naive-vs-aware normalization as Admin.is_locked() - SQLite drops
    # the timezone on round-trip, PostgreSQL does not.
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < utcnow():
        return None

    return admin


def complete_password_reset(admin: Admin, new_password: str) -> None:
    """Sets a new password and clears the token (single-use) and any lockout."""
    admin.password_hash = hash_password(new_password)
    admin.reset_token_hash = None
    admin.reset_token_expires_at = None
    admin.failed_login_attempts = 0
    admin.locked_until = None
    db.session.commit()


def logout():
    session.clear()


def current_admin():
    admin_id = session.get("admin_id")
    if not admin_id:
        return None
    return db.session.get(Admin, admin_id)


def admin_required(view_func):
    """Server-side session check for every protected admin route/API.

    The frontend never decides who gets in — every sensitive endpoint
    re-verifies the session here, independent of any client-side routing.
    """

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            if request.path.startswith(f"/{current_app.config['ADMIN_URL_PREFIX']}/api/"):
                abort(401)
            return redirect(url_for("admin.login", next=request.path))

        admin = current_admin()
        if not admin:
            session.clear()
            return redirect(url_for("admin.login"))

        return view_func(*args, **kwargs)

    return wrapped
