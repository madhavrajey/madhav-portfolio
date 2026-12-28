import os
import uuid

from flask import (
    Blueprint, render_template, request, redirect, url_for, session,
    jsonify, current_app, abort
)
from werkzeug.utils import secure_filename

from app.extensions import db, limiter
from app.models import Project, Testimonial, SiteSettings, ContactMessage, slugify
from app.auth import (
    attempt_login, logout, admin_required, current_admin, hash_password,
    start_password_reset, verify_reset_token, complete_password_reset,
    MIN_PASSWORD_LENGTH, RESET_TOKEN_TTL_MINUTES,
)
from app.validators import clean_text, is_valid_email
from app.mailer import send_email


def build_admin_blueprint(url_prefix: str):
    """Builds the admin blueprint with its URL prefix read from config.

    Keeping this as a factory (rather than a module-level Blueprint with a
    hardcoded prefix) means the entire private admin path is controlled by
    the ADMIN_URL_PREFIX environment variable and appears nowhere else in
    the codebase or templates.
    """
    admin_bp = Blueprint("admin", __name__, url_prefix=f"/{url_prefix}")

    # ------------------------------------------------------------------
    # Auth
    # ------------------------------------------------------------------
    @admin_bp.route("/login", methods=["GET", "POST"])
    @limiter.limit("10 per minute")
    def login():
        if session.get("admin_id"):
            return redirect(url_for("admin.dashboard"))

        error = None
        if request.method == "POST":
            email = request.form.get("email", "")
            password = request.form.get("password", "")
            success, message = attempt_login(email, password)
            if success:
                next_url = request.args.get("next")
                # Only allow internal redirect targets to avoid open-redirect.
                if next_url and next_url.startswith(f"/{url_prefix}"):
                    return redirect(next_url)
                return redirect(url_for("admin.dashboard"))
            error = message

        reset_success = request.args.get("reset") == "ok"
        return render_template("admin/login.html", error=error, reset_success=reset_success)

    @admin_bp.route("/logout", methods=["POST"])
    def logout_view():
        logout()
        return redirect(url_for("admin.login"))

    @admin_bp.route("/forgot-password", methods=["GET", "POST"])
    @limiter.limit("5 per hour")
    def forgot_password():
        if session.get("admin_id"):
            return redirect(url_for("admin.dashboard"))

        sent = False
        diag = None
        if request.method == "POST":
            email = request.form.get("email", "")
            token = start_password_reset(email)
            if token:
                reset_url = url_for("admin.reset_password", token=token, _external=True)
                try:
                    sent_ok = send_email(
                        subject="Reset your admin password",
                        to=email.strip().lower(),
                        body=(
                            "A password reset was requested for your admin account.\n\n"
                            f"Reset it here (this link expires in {RESET_TOKEN_TTL_MINUTES} minutes):\n"
                            f"{reset_url}\n\n"
                            "If you didn't request this, you can safely ignore this email - "
                            "your password won't change unless that link is used."
                        ),
                    )
                    diag = f"token_issued=True sent_ok={sent_ok}"
                except Exception as exc:
                    sent_ok = False
                    diag = f"token_issued=True EXCEPTION={type(exc).__name__}: {exc}"
                if not sent_ok:
                    current_app.logger.warning(
                        "Password reset token was issued but the email could not be sent "
                        "(SMTP not configured or send failed)."
                    )
            else:
                diag = "token_issued=False (no matching admin account for that email)"
            # Always the same response whether or not the email exists, so
            # this form can't be used to discover admin accounts.
            sent = True

        return render_template(
            "admin/forgot_password.html",
            sent=sent,
            diag=(diag if request.args.get("diag") == "1" else None),
        )

    @admin_bp.route("/reset-password/<token>", methods=["GET", "POST"])
    @limiter.limit("10 per hour")
    def reset_password(token):
        if session.get("admin_id"):
            return redirect(url_for("admin.dashboard"))

        admin = verify_reset_token(token)
        if not admin:
            return render_template("admin/reset_password.html", invalid=True)

        error = None
        if request.method == "POST":
            password = request.form.get("password", "")
            confirm = request.form.get("confirm_password", "")
            if password != confirm:
                error = "Passwords do not match."
            elif len(password) < MIN_PASSWORD_LENGTH:
                error = f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
            else:
                complete_password_reset(admin, password)
                return redirect(url_for("admin.login", reset="ok"))

        return render_template("admin/reset_password.html", invalid=False, error=error)

    # ------------------------------------------------------------------
    # Dashboard
    # ------------------------------------------------------------------
    @admin_bp.route("/")
    @admin_bp.route("/dashboard")
    @admin_required
    def dashboard():
        total = Project.query.count()
        published = Project.query.filter_by(status="published").count()
        drafts = Project.query.filter_by(status="draft").count()
        testimonials = Testimonial.query.count()
        recent = Project.query.order_by(Project.created_at.desc()).limit(5).all()
        unread_messages = ContactMessage.query.filter_by(is_read=False).count()
        return render_template(
            "admin/dashboard.html",
            admin=current_admin(),
            total=total, published=published, drafts=drafts,
            testimonials=testimonials, recent=recent,
            unread_messages=unread_messages,
        )

    # ------------------------------------------------------------------
    # Projects — page views
    # ------------------------------------------------------------------
    @admin_bp.route("/projects")
    @admin_required
    def projects_list():
        projects = Project.query.order_by(Project.created_at.desc()).all()
        return render_template("admin/projects.html", projects=projects, admin=current_admin())

    @admin_bp.route("/projects/new")
    @admin_required
    def project_new():
        return render_template("admin/project_form.html", project=None, admin=current_admin())

    @admin_bp.route("/projects/<int:project_id>/edit")
    @admin_required
    def project_edit(project_id):
        project = db.session.get(Project, project_id) or abort(404)
        return render_template("admin/project_form.html", project=project, admin=current_admin())

    # ------------------------------------------------------------------
    # Projects — JSON API (every route re-checks auth via admin_required)
    # ------------------------------------------------------------------
    def _allowed_image(filename: str) -> bool:
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        return ext in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]

    def _save_upload(file_storage):
        if not file_storage or not file_storage.filename:
            return None
        if not _allowed_image(file_storage.filename):
            abort(400, description="Unsupported image type.")
        safe_name = secure_filename(file_storage.filename)
        unique_name = f"{uuid.uuid4().hex}_{safe_name}"

        # On Vercel the filesystem is read-only and ephemeral, so uploads go
        # to Vercel Blob storage instead of local disk when it's configured.
        if os.environ.get("BLOB_READ_WRITE_TOKEN"):
            from vercel.blob import sync as vercel_blob
            result = vercel_blob.put_blob(
                f"uploads/{unique_name}",
                file_storage.read(),
                access="public",
                content_type=file_storage.mimetype,
            )
            return result.url

        dest = os.path.join(current_app.config["UPLOAD_FOLDER"], unique_name)
        file_storage.save(dest)
        return f"/static/uploads/{unique_name}"

    @admin_bp.route("/api/projects", methods=["POST"])
    @admin_required
    def api_project_create():
        title = clean_text(request.form.get("title"), 200)
        if not title:
            return jsonify(success=False, error="Title is required."), 400

        base_slug = slugify(title)
        slug = base_slug
        counter = 1
        while Project.query.filter_by(slug=slug).first():
            counter += 1
            slug = f"{base_slug}-{counter}"

        image_path = _save_upload(request.files.get("image"))

        project = Project(
            title=title,
            slug=slug,
            short_description=clean_text(request.form.get("short_description"), 300),
            description=clean_text(request.form.get("description"), 8000),
            image_path=image_path,
            category=clean_text(request.form.get("category"), 50) or "Websites",
            technologies=clean_text(request.form.get("technologies"), 500),
            live_url=clean_text(request.form.get("live_url"), 500),
            github_url=clean_text(request.form.get("github_url"), 500),
            featured=request.form.get("featured") == "on",
            status="published" if request.form.get("status") == "published" else "draft",
        )
        db.session.add(project)
        db.session.commit()
        return jsonify(success=True, id=project.id, redirect=url_for("admin.projects_list"))

    @admin_bp.route("/api/projects/<int:project_id>", methods=["POST"])
    @admin_required
    def api_project_update(project_id):
        project = db.session.get(Project, project_id) or abort(404)

        title = clean_text(request.form.get("title"), 200)
        if not title:
            return jsonify(success=False, error="Title is required."), 400

        project.title = title
        project.short_description = clean_text(request.form.get("short_description"), 300)
        project.description = clean_text(request.form.get("description"), 8000)
        project.category = clean_text(request.form.get("category"), 50) or "Websites"
        project.technologies = clean_text(request.form.get("technologies"), 500)
        project.live_url = clean_text(request.form.get("live_url"), 500)
        project.github_url = clean_text(request.form.get("github_url"), 500)
        project.featured = request.form.get("featured") == "on"
        project.status = "published" if request.form.get("status") == "published" else "draft"

        new_image = _save_upload(request.files.get("image"))
        if new_image:
            project.image_path = new_image

        db.session.commit()
        return jsonify(success=True, redirect=url_for("admin.projects_list"))

    @admin_bp.route("/api/projects/<int:project_id>/delete", methods=["POST"])
    @admin_required
    def api_project_delete(project_id):
        project = db.session.get(Project, project_id) or abort(404)
        db.session.delete(project)
        db.session.commit()
        return jsonify(success=True)

    @admin_bp.route("/api/projects/<int:project_id>/toggle-status", methods=["POST"])
    @admin_required
    def api_project_toggle_status(project_id):
        project = db.session.get(Project, project_id) or abort(404)
        project.status = "draft" if project.status == "published" else "published"
        db.session.commit()
        return jsonify(success=True, status=project.status)

    # ------------------------------------------------------------------
    # Testimonials
    # ------------------------------------------------------------------
    @admin_bp.route("/testimonials")
    @admin_required
    def testimonials_list():
        items = Testimonial.query.order_by(Testimonial.created_at.desc()).all()
        return render_template("admin/testimonials.html", items=items, admin=current_admin())

    @admin_bp.route("/api/testimonials", methods=["POST"])
    @admin_required
    def api_testimonial_create():
        name = clean_text(request.form.get("client_name"), 150)
        message = clean_text(request.form.get("message"), 2000)
        if not name or not message:
            return jsonify(success=False, error="Name and message are required."), 400
        try:
            rating = max(1, min(5, int(request.form.get("rating", 5))))
        except ValueError:
            rating = 5
        t = Testimonial(
            client_name=name,
            role_company=clean_text(request.form.get("role_company"), 200),
            message=message,
            rating=rating,
            published=request.form.get("published") == "on",
        )
        db.session.add(t)
        db.session.commit()
        return jsonify(success=True)

    @admin_bp.route("/api/testimonials/<int:t_id>/delete", methods=["POST"])
    @admin_required
    def api_testimonial_delete(t_id):
        t = db.session.get(Testimonial, t_id) or abort(404)
        db.session.delete(t)
        db.session.commit()
        return jsonify(success=True)

    @admin_bp.route("/api/testimonials/<int:t_id>/toggle", methods=["POST"])
    @admin_required
    def api_testimonial_toggle(t_id):
        t = db.session.get(Testimonial, t_id) or abort(404)
        t.published = not t.published
        db.session.commit()
        return jsonify(success=True, published=t.published)

    # ------------------------------------------------------------------
    # Messages (read-only inbox for the contact form)
    # ------------------------------------------------------------------
    @admin_bp.route("/messages")
    @admin_required
    def messages_list():
        items = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
        return render_template("admin/messages.html", items=items, admin=current_admin())

    @admin_bp.route("/api/messages/<int:m_id>/read", methods=["POST"])
    @admin_required
    def api_message_mark_read(m_id):
        m = db.session.get(ContactMessage, m_id) or abort(404)
        m.is_read = True
        db.session.commit()
        return jsonify(success=True)

    # ------------------------------------------------------------------
    # Settings
    # ------------------------------------------------------------------
    @admin_bp.route("/settings", methods=["GET", "POST"])
    @admin_required
    def settings_view():
        settings = SiteSettings.get_solo()
        saved = False
        error = None
        if request.method == "POST":
            email = request.form.get("contact_email", "").strip()
            if email and not is_valid_email(email):
                error = "Please enter a valid contact email."
            else:
                settings.display_name = clean_text(request.form.get("display_name"), 150) or "Madhav"
                settings.tagline = clean_text(request.form.get("tagline"), 300)
                settings.bio = clean_text(request.form.get("bio"), 4000)
                settings.contact_email = clean_text(email, 255)
                settings.linkedin_url = clean_text(request.form.get("linkedin_url"), 400)
                settings.github_url = clean_text(request.form.get("github_url"), 400)
                settings.meta_title = clean_text(request.form.get("meta_title"), 200) or "Madhav — Web Developer"
                settings.meta_description = clean_text(request.form.get("meta_description"), 300)
                db.session.commit()
                saved = True
        return render_template("admin/settings.html", settings=settings, saved=saved, error=error, admin=current_admin())

    @admin_bp.route("/settings/password", methods=["POST"])
    @admin_required
    def change_password():
        from app.auth import verify_password

        admin = current_admin()
        current_pw = request.form.get("current_password", "")
        new_pw = request.form.get("new_password", "")
        confirm_pw = request.form.get("confirm_password", "")

        error = None
        if not verify_password(admin.password_hash, current_pw):
            error = "Current password is incorrect."
        elif len(new_pw) < 10:
            error = "New password must be at least 10 characters."
        elif new_pw != confirm_pw:
            error = "New passwords do not match."

        if error:
            return render_template("admin/settings.html", settings=SiteSettings.get_solo(),
                                    saved=False, error=error, admin=admin)

        admin.password_hash = hash_password(new_pw)
        db.session.commit()
        return render_template("admin/settings.html", settings=SiteSettings.get_solo(),
                                saved=True, error=None, admin=admin,
                                password_changed=True)

    return admin_bp
