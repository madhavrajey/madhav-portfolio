import re
import secrets
from datetime import datetime, timezone

from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-") or secrets.token_hex(4)


class Admin(db.Model):
    """Admin/owner account. Only ever one or a handful of rows."""

    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    # Only the Argon2 hash is ever stored — never a plaintext password.
    password_hash = db.Column(db.String(255), nullable=False)

    failed_login_attempts = db.Column(db.Integer, default=0, nullable=False)
    locked_until = db.Column(db.DateTime(timezone=True), nullable=True)
    last_login_at = db.Column(db.DateTime(timezone=True), nullable=True)

    # Forgot-password flow. Only the SHA-256 hash of the reset token is ever
    # stored (never the raw token itself) so a database leak alone can't be
    # used to take over the account - the raw token only ever exists in the
    # emailed link.
    reset_token_hash = db.Column(db.String(64), nullable=True, index=True)
    reset_token_expires_at = db.Column(db.DateTime(timezone=True), nullable=True)

    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    def is_locked(self) -> bool:
        locked_until = self.locked_until
        if locked_until is None:
            return False
        # SQLite drops the timezone on round-trip (unlike PostgreSQL), which
        # made this comparison raise instead of just returning False once the
        # lock had expired. Treat a naive value as UTC, since that's what
        # utcnow() always writes.
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        return locked_until > utcnow()


class Project(db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(220), unique=True, nullable=False, index=True)
    short_description = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    image_path = db.Column(db.String(400), nullable=True)

    category = db.Column(db.String(50), nullable=False, default="Websites")
    technologies = db.Column(db.String(500), nullable=False, default="")  # comma-separated

    live_url = db.Column(db.String(500), nullable=True)
    github_url = db.Column(db.String(500), nullable=True)

    featured = db.Column(db.Boolean, default=False, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="draft")  # draft | published

    display_order = db.Column(db.Integer, default=0, nullable=False)

    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    def tech_list(self):
        return [t.strip() for t in self.technologies.split(",") if t.strip()]

    def to_public_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "slug": self.slug,
            "short_description": self.short_description,
            "description": self.description,
            "image": self.image_path,
            "category": self.category,
            "technologies": self.tech_list(),
            "live_url": self.live_url,
            "github_url": self.github_url,
            "featured": self.featured,
        }


class Testimonial(db.Model):
    __tablename__ = "testimonials"

    id = db.Column(db.Integer, primary_key=True)
    client_name = db.Column(db.String(150), nullable=False)
    role_company = db.Column(db.String(200), nullable=True)
    message = db.Column(db.Text, nullable=False)
    profile_image = db.Column(db.String(400), nullable=True)
    rating = db.Column(db.Integer, nullable=False, default=5)  # 1-5
    published = db.Column(db.Boolean, default=False, nullable=False)

    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class ContactMessage(db.Model):
    __tablename__ = "contact_messages"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    project_type = db.Column(db.String(100), nullable=True)
    message = db.Column(db.Text, nullable=False)

    is_read = db.Column(db.Boolean, default=False, nullable=False)
    ip_address = db.Column(db.String(64), nullable=True)

    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class SiteSettings(db.Model):
    """Single-row table of site-wide editable content."""

    __tablename__ = "site_settings"

    id = db.Column(db.Integer, primary_key=True)

    display_name = db.Column(db.String(150), nullable=False, default="Madhav")
    tagline = db.Column(db.String(300), nullable=False,
                         default="You bring the idea. I turn it into something people remember.")
    bio = db.Column(db.Text, nullable=False, default="")
    contact_email = db.Column(db.String(255), nullable=True)

    linkedin_url = db.Column(db.String(400), nullable=True)
    github_url = db.Column(db.String(400), nullable=True)

    meta_title = db.Column(db.String(200), nullable=False, default="Madhav — Web Developer")
    meta_description = db.Column(db.String(300), nullable=False,
                                  default="Madhav builds modern, responsive, purposeful websites.")

    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    @staticmethod
    def get_solo():
        settings = SiteSettings.query.first()
        if not settings:
            settings = SiteSettings()
            db.session.add(settings)
            db.session.commit()
        return settings
