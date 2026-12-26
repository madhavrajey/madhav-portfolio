"""
Checks the current environment for the exact insecure example values from
.env.example, before you deploy.

This reads environment variables only — the same ones Config reads — and
never touches the database or starts the app, so it's safe to run against
a half-configured environment. Run it from wherever the real values will
actually be read from:

    python check_deploy_ready.py                 # checks this machine's .env
    ENV_FILE=/path/to/other/.env python check_deploy_ready.py

On a host that sets environment variables through its own dashboard
instead of a .env file (Render, Railway, a VPS with systemd, etc.), run
this script there too, in that same environment, right before starting
gunicorn — that's what actually proves the real values took effect.

Exit code is 0 if nothing dangerous was found, 1 otherwise.
"""
import os
import sys

from dotenv import load_dotenv

ENV_PLACEHOLDERS = {
    "SECRET_KEY": "change-this-to-a-random-64-character-hex-string",
    "ADMIN_URL_PREFIX": "secure-admin-7x9",
    "ADMIN_SEED_EMAIL": "you@example.com",
    "ADMIN_SEED_PASSWORD": "ChangeThisToAStrongPassword!123",
}


def _truthy(value):
    return (value or "").strip().lower() in {"1", "true", "yes", "on"}


def main():
    load_dotenv(os.environ.get("ENV_FILE", ".env"))

    failures = []
    warnings = []

    for key, placeholder in ENV_PLACEHOLDERS.items():
        value = os.environ.get(key, "")
        if not value:
            failures.append(f"{key} is not set at all.")
        elif value == placeholder:
            failures.append(
                f"{key} is still the example placeholder from .env.example. "
                f"Run generate_secrets.py and use a fresh value."
            )

    secret_key = os.environ.get("SECRET_KEY", "")
    if secret_key and secret_key != ENV_PLACEHOLDERS["SECRET_KEY"] and len(secret_key) < 32:
        warnings.append(
            f"SECRET_KEY is only {len(secret_key)} characters. "
            f"generate_secrets.py produces a 64-character one."
        )

    admin_pw = os.environ.get("ADMIN_SEED_PASSWORD", "")
    if admin_pw and admin_pw != ENV_PLACEHOLDERS["ADMIN_SEED_PASSWORD"] and len(admin_pw) < 10:
        failures.append("ADMIN_SEED_PASSWORD is under 10 characters - seed.py itself will refuse this.")

    if not _truthy(os.environ.get("SESSION_COOKIE_SECURE")):
        warnings.append(
            "SESSION_COOKIE_SECURE is not 'true'. Fine for local HTTP development; "
            "this must be true once the site is actually reachable over the internet, "
            "or session cookies can be sent unencrypted."
        )

    db_url = os.environ.get("DATABASE_URL", "")
    if db_url.startswith("sqlite"):
        warnings.append(
            "DATABASE_URL is SQLite. That's fine for a small personal site, but it "
            "means all your data lives in one file on one server with no built-in "
            "replication - make sure it's actually being backed up."
        )

    if os.environ.get("RATELIMIT_STORAGE_URI", "memory://") == "memory://":
        warnings.append(
            "RATELIMIT_STORAGE_URI is 'memory://'. Fine for a single process; if you "
            "ever run more than one gunicorn worker, each gets its own counter, so the "
            "real limit becomes (your limit) x (worker count). On a serverless host "
            "(Vercel) it resets on every cold start - point it at a real store (e.g. "
            "Upstash Redis) if the login rate limit needs to hold up there."
        )

    if db_url.startswith("sqlite") and os.environ.get("VERCEL"):
        failures.append(
            "DATABASE_URL is SQLite but this looks like Vercel. Vercel's filesystem "
            "is read-only and reset between invocations, so writes would silently "
            "vanish. Use a real Postgres DATABASE_URL (e.g. Neon) instead."
        )

    if os.environ.get("VERCEL") and not os.environ.get("BLOB_READ_WRITE_TOKEN"):
        warnings.append(
            "BLOB_READ_WRITE_TOKEN is not set. On Vercel, project image uploads fall "
            "back to local disk, which is read-only/ephemeral there - connect a Vercel "
            "Blob store to the project so uploads persist."
        )

    print("Deploy-readiness check\n" + "=" * 23)
    if failures:
        print("\nBLOCKING - fix these before deploying:")
        for f in failures:
            print(f"  [BLOCKED] {f}")
    if warnings:
        print("\nWorth a look, not blocking:")
        for w in warnings:
            print(f"  ! {w}")
    if not failures and not warnings:
        print("\nNothing dangerous found in this environment.")

    print()
    if failures:
        print(f"{len(failures)} blocking issue(s). Fix them, then run this again.")
        sys.exit(1)
    print("No blocking issues. Safe to deploy as far as these checks go.")
    sys.exit(0)


if __name__ == "__main__":
    main()
