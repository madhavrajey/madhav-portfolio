import smtplib
import ssl
from email.message import EmailMessage

from flask import current_app


def send_email(subject: str, to: str, body: str, reply_to: str | None = None) -> bool:
    """Best-effort send using the app's configured SMTP relay.

    Returns True once the send didn't raise, False if SMTP isn't configured
    or the send failed. Never raises - a mail outage should never break the
    request that triggered it; failures are only logged.
    """
    smtp_host = current_app.config.get("SMTP_HOST")
    if not smtp_host or not to:
        return False

    username = current_app.config.get("SMTP_USERNAME")
    password = current_app.config.get("SMTP_PASSWORD")
    smtp_port = current_app.config.get("SMTP_PORT", 587)

    email = EmailMessage()
    email["Subject"] = subject
    email["From"] = username or to
    email["To"] = to
    if reply_to:
        email["Reply-To"] = reply_to
    email.set_content(body)

    try:
        if smtp_port == 465:
            with smtplib.SMTP_SSL(
                smtp_host, smtp_port, context=ssl.create_default_context(), timeout=10
            ) as smtp:
                if username and password:
                    smtp.login(username, password)
                smtp.send_message(email)
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as smtp:
                smtp.starttls(context=ssl.create_default_context())
                if username and password:
                    smtp.login(username, password)
                smtp.send_message(email)
        return True
    except (OSError, smtplib.SMTPException):
        current_app.logger.exception("Email send failed (subject=%r, to=%r).", subject, to)
        return False
