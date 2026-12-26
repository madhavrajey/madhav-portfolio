import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_email(value: str) -> bool:
    return bool(value) and bool(EMAIL_RE.match(value.strip())) and len(value) <= 255


def clean_text(value: str, max_len: int = 2000) -> str:
    """Strip and cap the length of free-text input before storage.

    HTML-escaping on the way in as well as Jinja's autoescaping on the way
    out meant every "&" and apostrophe a visitor typed was shown back to
    them literally escaped (e.g. "Tom &amp;amp; Jerry&amp;#x27;s"), and it
    also garbled the plain-text contact-form notification email. Every
    template in this app renders these values through Jinja's default
    autoescaping (no template uses `|safe` or `Markup` on them — verified),
    so that single layer is enough to block stored XSS; escaping twice only
    corrupted the content.
    """
    return (value or "").strip()[:max_len]


def validate_contact_form(form) -> dict:
    errors = {}
    name = (form.get("name") or "").strip()
    email = (form.get("email") or "").strip()
    project_type = (form.get("project_type") or "").strip()
    message = (form.get("message") or "").strip()
    # Honeypot field: real users never fill this (it's visually hidden).
    honeypot = (form.get("company_website") or "").strip()

    if honeypot:
        errors["_spam"] = "Spam detected."
        return errors

    if not name or len(name) < 2:
        errors["name"] = "Please enter your name."
    if len(name) > 150:
        errors["name"] = "Name is too long."

    if not is_valid_email(email):
        errors["email"] = "Please enter a valid email address."

    if len(project_type) > 100:
        errors["project_type"] = "Project type is too long."

    if not message or len(message) < 10:
        errors["message"] = "Please add a few details about your project (min 10 characters)."
    if len(message) > 5000:
        errors["message"] = "Message is too long."

    return errors
