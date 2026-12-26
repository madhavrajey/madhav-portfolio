import smtplib
import ssl
from email.message import EmailMessage

from flask import Blueprint, render_template, request, jsonify, send_from_directory, current_app

from app.extensions import db, limiter
from app.models import Project, Testimonial, SiteSettings, ContactMessage
from app.validators import validate_contact_form, clean_text

public_bp = Blueprint("public", __name__)


@public_bp.route("/")
def home():
    settings = SiteSettings.get_solo()
    projects = (
        Project.query.filter_by(status="published")
        .order_by(Project.featured.desc(), Project.display_order.asc(), Project.created_at.desc())
        .all()
    )
    testimonials = (
        Testimonial.query.filter_by(published=True).order_by(Testimonial.created_at.desc()).all()
    )
    categories = sorted({p.category for p in projects})
    return render_template(
        "index.html",
        settings=settings,
        projects=projects,
        testimonials=testimonials,
        categories=categories,
    )


@public_bp.route("/api/projects")
def api_projects():
    """JSON feed used for client-side filtering without a full reload."""
    projects = (
        Project.query.filter_by(status="published")
        .order_by(Project.featured.desc(), Project.display_order.asc(), Project.created_at.desc())
        .all()
    )
    return jsonify([p.to_public_dict() for p in projects])


@public_bp.route("/contact", methods=["POST"])
@limiter.limit("5 per minute")
def contact():
    errors = validate_contact_form(request.form)
    if errors:
        if "_spam" in errors:
            # Pretend success to the bot; don't reveal the honeypot exists.
            return jsonify(success=True), 200
        return jsonify(success=False, errors=errors), 400

    msg = ContactMessage(
        name=clean_text(request.form.get("name"), 150),
        email=clean_text(request.form.get("email"), 255),
        project_type=clean_text(request.form.get("project_type"), 100),
        message=clean_text(request.form.get("message"), 5000),
        ip_address=request.headers.get("X-Forwarded-For", request.remote_addr or "")[:64],
    )
    db.session.add(msg)
    db.session.commit()

    recipient = current_app.config.get("CONTACT_NOTIFY_EMAIL") or "madhaavrajey@gmail.com"
    smtp_host = current_app.config.get("SMTP_HOST")
    if smtp_host and recipient:
        email = EmailMessage()
        email["Subject"] = f"New portfolio contact message from {msg.name}"
        email["From"] = current_app.config.get("SMTP_USERNAME") or recipient
        email["To"] = recipient
        email["Reply-To"] = msg.email
        email.set_content(
            f"Name: {msg.name}\n"
            f"Email: {msg.email}\n"
            f"Project type: {msg.project_type or 'Not specified'}\n\n"
            f"{msg.message}"
        )

        try:
            smtp_port = current_app.config.get("SMTP_PORT", 587)
            if smtp_port == 465:
                with smtplib.SMTP_SSL(
                    smtp_host, smtp_port, context=ssl.create_default_context(), timeout=10
                ) as smtp:
                    _send_contact_email(smtp, email)
            else:
                with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as smtp:
                    smtp.starttls(context=ssl.create_default_context())
                    _send_contact_email(smtp, email)
        except (OSError, smtplib.SMTPException):
            current_app.logger.exception(
                "Contact message was saved, but its email notification could not be sent."
            )

    return jsonify(success=True, message="Thanks for reaching out. Your message has been received.")


def _send_contact_email(smtp, email):
    username = current_app.config.get("SMTP_USERNAME")
    password = current_app.config.get("SMTP_PASSWORD")
    if username and password:
        smtp.login(username, password)
    smtp.send_message(email)


@public_bp.route("/robots.txt")
def robots_txt():
    return current_app.response_class(
        "User-agent: *\nAllow: /\nSitemap: /sitemap.xml\n", mimetype="text/plain"
    )


@public_bp.route("/sitemap.xml")
def sitemap_xml():
    from flask import url_for

    pages = [url_for("public.home", _external=True)]
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for p in pages:
        xml.append(f"<url><loc>{p}</loc></url>")
    xml.append("</urlset>")
    return current_app.response_class("\n".join(xml), mimetype="application/xml")
