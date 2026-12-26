# Madhav — Developer Portfolio

A production-ready personal portfolio with a public marketing site and a completely
separate, authenticated admin panel for managing projects, testimonials, and site
content — no admin links, forms, or hints anywhere on the public pages.

**Stack:** Python 3.11+, Flask, SQLAlchemy, PostgreSQL (SQLite for local dev),
Argon2 password hashing, server-side sessions, Flask-WTF (CSRF), Flask-Limiter
(rate limiting), vanilla HTML/CSS/JS (no frontend framework).

---

## 1. Project structure

```
madhav-portfolio/
├── app/
│   ├── __init__.py          # App factory: extensions, blueprints, security headers, error handlers
│   ├── config.py            # All configuration read from environment variables
│   ├── extensions.py        # db, csrf, limiter singletons
│   ├── models.py            # Admin, Project, Testimonial, ContactMessage, SiteSettings
│   ├── auth.py               # Password hashing, login attempt/lockout logic, admin_required decorator
│   ├── validators.py         # Input validation + HTML-escaping helpers
│   ├── public/routes.py     # Public site: home, /api/projects, /contact, robots.txt, sitemap.xml
│   ├── admin/routes.py      # Admin blueprint — URL prefix built from config, every route protected
│   ├── templates/
│   │   ├── base.html, index.html        # Public site (single-page navigation)
│   │   ├── errors/                      # 404 / 429 / 500
│   │   └── admin/                       # Login, dashboard, projects, testimonials, messages, settings
│   └── static/
│       ├── css/style.css, admin.css
│       ├── js/main.js, admin.js
│       └── uploads/                     # Project images (created automatically)
├── seed.py                     # Creates the first admin account from .env
├── reset_admin_password.py     # CLI password reset (getpass, hidden input)
├── wsgi.py                     # Entry point for gunicorn / `python wsgi.py`
├── requirements.txt
├── .env.example                # Copy to .env and fill in real values
└── .gitignore
```

---

## 2. Local development setup

**Requirements:** Python 3.11+, PostgreSQL 14+ (or just use SQLite locally — see below).

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create your local environment file
cp .env.example .env
```

Open `.env` and set at minimum:

```bash
SECRET_KEY=<generate with the command below>
ADMIN_SEED_EMAIL=you@example.com
ADMIN_SEED_PASSWORD=<a strong password, 10+ characters>
SESSION_COOKIE_SECURE=false        # only for local HTTP development
# DATABASE_URL left as the sqlite default is fine for local dev
```

To receive contact-form notifications by email, also configure `SMTP_HOST`,
`SMTP_PORT`, `SMTP_USERNAME`, and `SMTP_PASSWORD` with your email provider's
SMTP settings. Contact notifications go to `madhaavrajey@gmail.com` by
default; set `CONTACT_NOTIFY_EMAIL` to use a different recipient. Messages are
saved to the admin inbox even if email delivery is unavailable.

Generate a strong `SECRET_KEY`:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Create the database tables and the first admin account:

```bash
python seed.py
```

This prints the private admin URL, e.g. `/secure-admin-7x9/login`. It is safe to
re-run — it won't duplicate the admin account or reset existing site settings.

Run the app:

```bash
python wsgi.py
```

Visit `http://127.0.0.1:5000/` for the public site and
`http://127.0.0.1:5000/secure-admin-7x9/login` for the admin panel (path comes
from `ADMIN_URL_PREFIX` in your `.env`).

---

## 3. Using PostgreSQL instead of SQLite

1. Create a database and user:
   ```sql
   CREATE DATABASE madhav_portfolio;
   CREATE USER portfolio_user WITH PASSWORD 'strong-db-password';
   GRANT ALL PRIVILEGES ON DATABASE madhav_portfolio TO portfolio_user;
   ```
2. In `.env`, set:
   ```bash
   DATABASE_URL=postgresql://portfolio_user:strong-db-password@localhost:5432/madhav_portfolio
   ```
3. Run `python seed.py` again — `db.create_all()` runs automatically on app startup
   and will create all tables in Postgres.

---

## 4. How the admin area is kept private

- The admin blueprint's URL prefix is read **once**, from `ADMIN_URL_PREFIX` in
  `config.py`, and is never hardcoded anywhere else — not in templates, not in the
  navbar, not in the footer.
- The public templates (`base.html`, `index.html`, error pages) contain no admin
  link, no login button, and no reference to the admin path. You can verify this
  yourself: `grep -ri admin app/templates/index.html app/templates/base.html`
  returns nothing.
- The private URL is **obscurity, not security**. Real protection comes from:
  1. **Authentication** — Argon2id password hashing (`app/auth.py`), never plaintext.
  2. **Server-side sessions** — Flask's signed, `HttpOnly`, `SameSite=Lax` cookies
     (not a JWT kept in `localStorage`, which JavaScript — and any XSS bug — could read).
  3. **`admin_required` decorator** — every single admin page *and* every admin
     JSON API endpoint re-checks `session["admin_id"]` server-side. The frontend
     never decides who gets in.
  4. **CSRF protection** (Flask-WTF) on every state-changing request.
  5. **Rate limiting** — login is limited to 10 attempts/minute per IP
     (Flask-Limiter), *and* independently, an account is locked for 15 minutes
     after 5 consecutive failed attempts, regardless of IP.
  6. **Generic error messages** — "Invalid email or password" never reveals
     whether an email is registered; a dummy hash is computed on unknown emails
     too, so response timing doesn't leak that information either.

### Changing the private admin URL

Edit `.env`:

```bash
ADMIN_URL_PREFIX=your-new-unguessable-path
```

Restart the app. That's the only place it needs to change.

### Resetting the admin password

Two ways:

- **In the admin panel:** Settings → Change Password (requires the current password).
- **From the command line** (useful if locked out):
  ```bash
  python reset_admin_password.py you@example.com
  ```
  You'll be prompted for the new password via `getpass` (input is hidden, never
  echoed or logged).

---

## 5. Managing projects & content

All content management happens inside the admin panel — nothing is hardcoded in
the public templates.

- **Add a project:** Dashboard → Add Project, or Projects → Add Project. Fill in
  title, descriptions, technologies, links, upload an image, choose a category,
  mark it Featured if it should be highlighted, and set status to Draft or
  Published.
- **Edit / delete:** Projects table → Edit or Delete (delete asks for confirmation
  first).
- **Publish / unpublish:** one click in the Projects table — published projects
  appear immediately on the public `/` page and `/api/projects` feed; drafts stay
  hidden.
- **Testimonials:** managed the same way under Testimonials. Only testimonials you
  mark Published are ever shown publicly. If none are published, the section
  shows a clean "check back soon" placeholder instead of fake content.
- **Site settings:** name, bio, tagline, contact email, social links, and SEO
  meta title/description are all editable under Settings — no code changes or
  redeploys needed for copy updates.
- **Contact messages:** every submission from the public contact form lands in
  the read-only Messages inbox in the admin panel. Email notifications are sent
  when SMTP is configured; see the setup section above.

---

## 6. Security considerations (production checklist)

- [ ] Set a long, random `SECRET_KEY` (never reuse the example value).
- [ ] Set `SESSION_COOKIE_SECURE=true` once serving over HTTPS (cookies are then
      only ever sent encrypted).
- [ ] Put the app behind HTTPS (e.g. via a reverse proxy / load balancer);
      `Strict-Transport-Security` is sent automatically once `SESSION_COOKIE_SECURE`
      is true.
- [ ] Use PostgreSQL with a dedicated, least-privilege database user in production.
- [ ] Change `ADMIN_URL_PREFIX` to a value nobody could guess — don't keep the
      example `secure-admin-7x9`.
- [ ] If running more than one worker/process, point `RATELIMIT_STORAGE_URI` at a
      shared store (e.g. Redis) — the default `memory://` limiter is per-process.
- [ ] Never commit `.env`. Only `.env.example` (with placeholder values) belongs
      in version control.
- [ ] Rotate the admin password periodically via Settings or
      `reset_admin_password.py`.
- [ ] Review uploaded file limits (`MAX_UPLOAD_SIZE_MB`, allowed extensions) if
      your hosting environment has different constraints.

What's already implemented:

| Area | Implementation |
|---|---|
| Password storage | Argon2id hash only (`argon2-cffi`); plaintext is never stored or logged |
| Sessions | Signed, `HttpOnly`, `SameSite=Lax` server-side cookies with a configurable expiry (default 45 min) |
| CSRF | Flask-WTF `CSRFProtect` on all state-changing routes |
| Brute force | Per-IP rate limit on `/login` (10/min) **and** per-account lockout (5 failed attempts → 15 min lock) |
| Authorization | `admin_required` decorator server-side-checks every admin page and API route |
| Input validation | Server-side validation + length caps on every form field; HTML-escaping before storage |
| File uploads | Extension allow-list, random filenames, size limit enforced by `MAX_CONTENT_LENGTH` |
| Injection protection | SQLAlchemy ORM (parameterized queries) throughout — no raw SQL string building |
| XSS | Jinja2 autoescaping + input escaping on write; strict `Content-Security-Policy` header |
| Security headers | `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, CSP on every response |
| Error handling | Generic 404/429/500 pages; stack traces never shown to visitors |
| Secrets | Read only from environment variables (`.env`, never committed); nothing sensitive ships in frontend code |

---

## 7. Deploying to production

Example using **gunicorn** behind a reverse proxy (nginx, Caddy, etc.) — adapt to
your host (Render, Railway, a VPS, etc.):

```bash
pip install -r requirements.txt
cp .env.example .env    # then fill in real production values
python seed.py           # creates the first admin account, once
gunicorn -w 4 -b 0.0.0.0:8000 wsgi:app
```

Minimal nginx reverse-proxy snippet:

```nginx
server {
    listen 443 ssl http2;
    server_name yourdomain.com;

    location /static/ {
        alias /path/to/madhav-portfolio/app/static/;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Set `SESSION_COOKIE_SECURE=true` in `.env` once HTTPS is active.

---

## 8. Final quality checklist

**Public site:** Home, About, Why Work With Me, Services, Projects (dynamic,
filterable), Testimonials (hidden gracefully with no content), Contact (validated
client + server side, honeypot spam protection, rate-limited), responsive nav with
mobile hamburger menu, smooth scroll + active-section indication, `prefers-reduced-motion`
respected, SEO meta tags + Open Graph + `robots.txt` + `sitemap.xml`.

**Admin:** private configurable URL, Argon2-hashed login, account lockout +
IP rate limiting, dashboard stats, full project CRUD with publish/unpublish,
testimonial management, read-only contact inbox, settings page, secure password
change, logout, every admin API route independently authenticated server-side.

**No admin trace on the public site** — verified: no login button, no nav link,
no footer link, no dashboard link anywhere in `app/templates/index.html` or
`app/templates/base.html`.
