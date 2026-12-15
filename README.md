# Portfolio Backend API

A lightweight, production-minded Django REST Framework API for managing and serving portfolio content.

## Tech Stack

- Python 3.11+
- Django 5.x
- Django REST Framework
- django-filter
- Pillow
- python-decouple
- SQLite locally; Supabase PostgreSQL for deployment

## Setup

Create and activate a virtual environment:

```bash
python -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements/dev.txt
```

Create a local environment file:

```bash
cp .env.example .env
```

Update `.env` with a real `SECRET_KEY` before running the app.

Run migrations:

```bash
python manage.py migrate
```

Create an admin user:

```bash
DJANGO_SUPERUSER_USERNAME=admin \
DJANGO_SUPERUSER_EMAIL=admin@example.com \
DJANGO_SUPERUSER_PASSWORD=change-me-now \
python manage.py createsuperuser --noinput
```

Seed sample portfolio data:

```bash
python manage.py seed_portfolio
```

For multi-user portfolio support, use a profile `username` and filter API requests with it:

```text
/api/v1/about/?username=aamir
/api/v1/projects/?username=aamir
/api/v1/skills/?username=aamir
```

## Contact Email Delivery

The API saves each valid message first. A missing key or failed email request
leaves the message available in the dashboard inbox. In /dashboard/email/, enter a sending-only Resend key and confirm your
admin password. Use Send test email to verify the configured sender. The saved
profile key overrides an optional server-wide RESEND_API_KEY. Removing it
restores that fallback. Revoke old keys in Resend separately.

Profile keys use Fernet encryption derived from the Django SECRET_KEY. Keep
that server secret stable and private. If you rotate it, replace profile keys
through the dashboard. Use a persistent database. Never commit database files.

The default sender `onboarding@resend.dev` is for testing with the account's own
email. For production, verify a sending domain in Resend and set
`RESEND_FROM_EMAIL` to an address on it. The recipient comes from the profile
or `CONTACT_FALLBACK_EMAIL`. Reply-To uses the visitor's email address.

`email_sent` records provider acceptance. Check Resend logs for final delivery.
After fixing a configuration problem, open the saved message in the dashboard
and request a notification. Keep the deployment database and uploads persistent.

Run the development server:

```bash
python manage.py runserver
```

## Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/about/` | Get profile |
| GET | `/api/v1/projects/` | List projects (filter: `is_featured`, `tech_stack`, `tech_stack__category`; search: `title`, `short_description`) |
| GET | `/api/v1/projects/<slug>/` | Project detail |
| GET | `/api/v1/skills/` | Skills grouped by category |
| POST | `/api/v1/contact/` | Submit contact message |

## Admin Content

Use `/admin/` to manage profile details, projects, project images, tech stacks, skill categories, skills, and contact messages.

The public API is read-only except for contact submissions. Contact messages are read-only in the admin and can be marked as read with the admin action.

## Environment Variables

The app reads configuration with `python-decouple`. Set DATABASE_URL to use Supabase PostgreSQL; leaving it empty keeps local SQLite.

| Key | Example | Notes |
|---|---|---|
| `SECRET_KEY` | `django-insecure-change-me` | Required |
| `DEBUG` | `True` | `True` for local development |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated host list |
| `SQLITE_DB_PATH` | `/opt/render/project/src/db.sqlite3` | Optional; defaults to project `db.sqlite3` |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173` | Comma-separated frontend origins |
| `CSRF_TRUSTED_ORIGINS` | `http://localhost:5173` | Needed for trusted frontend domains |

## Production Deployment

This backend is now prepared for deployment on platforms like Render.

Production entrypoints:

```bash
./build.sh
bash start.sh
```

Recommended production variables:

```bash
DJANGO_SETTINGS_MODULE=config.settings.prod
DATABASE_URL=<Supabase Session pooler URI>
ALLOWED_HOSTS=your-backend-domain.onrender.com
CORS_ALLOWED_ORIGINS=https://your-frontend-domain.vercel.app
CSRF_TRUSTED_ORIGINS=https://your-frontend-domain.vercel.app
```

See [`DEPLOYMENT.md`](../DEPLOYMENT.md) for the full frontend + backend flow.

## Free Render + Supabase deployment

Use Render Free with `./build.sh` as the build command and `bash start.sh` as the start command.
Set DATABASE_URL in Render to the dedicated application role's Supabase Session pooler URI (port 5432).
Keep Django tables in the private portfolio_app schema. Set the portfolio_django
role's default search path to portfolio_app and verify it before running migrations.
The anon and authenticated API roles must not have access to this schema.
Replace the password placeholder with the database password; URL-encode special characters.
Never put this URI in frontend VITE variables, GitHub, or chat. The Supabase HTTPS project URL is not a database connection URI.
The application requires TLS for PostgreSQL connections. Leaving DATABASE_URL empty uses
local SQLite. Check that /api/v1/health/ reports database_engine as postgresql and
notification_storage_ready as true after deploying. Never commit SQLite files or
copy old session data, publicly exposed password hashes or encrypted API keys into
a new environment. Re-enter the Resend key using the production dashboard.

The start script runs Django migrations to create tables. Existing SQLite portfolio data and admin accounts
are not transferred automatically; preserve the source database and import its data separately.
Database records in Supabase survive Render restarts. Uploaded files still need external storage;
local Render uploads remain ephemeral. No paid Render disk or Render PostgreSQL instance is created.
Portfolio notifications use HTTPS without an SMTP connection.
See https://supabase.com/docs/guides/database/connecting-to-postgres for connection options.
