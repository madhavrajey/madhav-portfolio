"""
Generates fresh, random values for production secrets.

This prints to the screen only — it never writes to .env or any other
file, and it never commits anything. Deliberately so: production secrets
belong in your hosting platform's own environment-variable settings (its
dashboard, or `systemd`'s EnvironmentFile, or a secrets manager), not in a
file that could end up in a git repo, a backup, or a support ticket.

Usage:
    python generate_secrets.py

Copy each value this prints into your host's environment-variable
settings. Run it again any time you want to rotate a value — a fresh
SECRET_KEY, for instance, logs out every existing admin session.
"""
import secrets
import string


def strong_password(length: int = 20) -> str:
    # Mixed alphabet, not just hex, so a 20-character result is far
    # stronger than the 10-character minimum the app itself enforces.
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*-_"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def main():
    print("Fresh production secrets - paste these into your host's")
    print("environment-variable settings, not into any file in this repo.\n")

    print(f"SECRET_KEY={secrets.token_hex(32)}")
    print(f"ADMIN_SEED_PASSWORD={strong_password()}")
    print(f"ADMIN_URL_PREFIX={secrets.token_hex(8)}")

    print(
        "\nNotes:\n"
        "- SECRET_KEY: signs session cookies. Changing it later logs every\n"
        "  admin out at once - that's expected, not a bug.\n"
        "- ADMIN_SEED_PASSWORD: used once by seed.py to create the first\n"
        "  admin account. Change it again from the admin Settings page\n"
        "  right after your first login - don't keep using this value.\n"
        "- ADMIN_URL_PREFIX: the private admin path. Changing it logs out\n"
        "  anyone with the old link bookmarked.\n"
        "- Only ever paste these into your host's dashboard / secrets\n"
        "  manager - never into .env on a server you deploy from a repo,\n"
        "  and never into a commit, issue, or chat message.\n"
    )


if __name__ == "__main__":
    main()
