import os

from flask import Flask

from app.config import Config
from app.extensions import db, csrf, limiter


def create_app(config_class: type = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    # --- Extensions -----------------------------------------------------
    db.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    try:
        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    except OSError:
        # Read-only filesystem (e.g. Vercel) without the folder already
        # bundled — harmless as long as uploads go to Blob storage instead.
        pass

    # --- Blueprints -------------------------------------------------------
    from app.public.routes import public_bp
    from app.admin.routes import build_admin_blueprint

    app.register_blueprint(public_bp)

    # The admin blueprint's URL prefix is built entirely from config, so the
    # private path lives in one place (ADMIN_URL_PREFIX) and nowhere else.
    admin_bp = build_admin_blueprint(app.config["ADMIN_URL_PREFIX"])
    app.register_blueprint(admin_bp)

    # --- Security headers on every response -------------------------------
    @app.after_request
    def set_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "img-src 'self' data: https:; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "script-src 'self'; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self'"
        )
        if app.config.get("SESSION_COOKIE_SECURE"):
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    # --- Generic error handlers (never leak internals) ---------------------
    @app.errorhandler(404)
    def not_found(_e):
        from flask import render_template
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_e):
        from flask import render_template
        db.session.rollback()
        return render_template("errors/500.html"), 500

    @app.errorhandler(429)
    def rate_limited(_e):
        from flask import jsonify, request as req
        if req.path.startswith(f"/{app.config['ADMIN_URL_PREFIX']}"):
            return jsonify(error="Too many requests. Please slow down and try again shortly."), 429
        from flask import render_template
        return render_template("errors/429.html"), 429

    with app.app_context():
        db.create_all()

    return app
