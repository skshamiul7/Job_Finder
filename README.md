# Job Finder

Job Finder is a Flask web application that searches job listings, ranks them against a user's career interests, and helps track opportunities. It is designed with job seekers in Bangladesh in mind and supports searches across a range of professions.

## Features

- Search job sources using one or more job titles, skills, and a location.
- Rank results by relevance and show a short explanation for each match.
- Upload a text-based PDF CV to extract skills and suggest job titles.
- Manage a profile, profile picture, CV, and job statuses (new, saved, applied, or ignored).
- Keep each user's profile, search preferences, and saved jobs separate.
- Use PostgreSQL (Neon) for both local development and hosted deployments.
- Use a responsive interface designed for desktop, tablet, and mobile screens.

## How it works

1. The user selects job titles, skills, location, and enabled job sources.
2. The Flask server collects listings from those sources. Each source can fail independently, so a problem with one site does not necessarily stop the full search.
3. Job Finder compares listing titles and descriptions with the user's criteria, then ranks and explains the results.
4. The user can save, apply to, or ignore listings. Account information and application data are stored in PostgreSQL.
5. If a CV is uploaded, its readable text is analyzed to identify skills and suggest relevant job titles. Scanned image-only PDFs may not provide extractable text.

Search results depend on the availability and current structure of third-party job sites. Listings are not guaranteed to be complete or current.

## Technology

- **Backend:** Python, Flask
- **Database:** PostgreSQL, using Neon for hosted and local application runs
- **Frontend:** HTML, CSS, and JavaScript
- **Job collection and matching:** site-specific scrapers and project matching logic
- **Deployment:** Gunicorn on Render

### Project structure

| File or directory | Purpose |
|---|---|
| `app.py` | Flask routes, authentication, and application startup |
| `db.py` | PostgreSQL connection, schema initialization, and data access |
| `scrapers.py` | Job-site collection |
| `matcher.py` | Job relevance scoring |
| `cv_parser.py`, `cv_analyzer.py` | PDF text extraction and CV analysis |
| `recommender.py`, `knowledge.py` | Job-title recommendations and profession knowledge |
| `templates/`, `static/` | Web pages, styles, and browser-side code |
| `tests/` | Backend, database-integrity, and mobile browser tests |
| `render.yaml` | Render Blueprint configuration |

## Requirements

- Python 3.10 or newer
- A PostgreSQL database and its connection URL (Neon is configured for this project)
- Git for cloning or publishing the project

## Run locally on Windows

### 1. Get the project and install dependencies

Open PowerShell in the project directory:

```powershell
python -m pip install -r requirements.txt
```

### 2. Configure the environment

Create `.env` from the template if you do not already have one:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Set the following values in `.env`:

```dotenv
DATABASE_URL=postgresql://USER:PASSWORD@HOST/DATABASE?sslmode=require
FLASK_SECRET_KEY=replace-with-a-private-random-value
COOKIE_SECURE=false
```

Use the connection string provided by your Neon project. Generate a signing key locally:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Replace the example `FLASK_SECRET_KEY` with the generated value. Keep `.env` private; it is ignored by Git. Do not paste credentials into source code, commits, or public messages.

`COOKIE_SECURE=false` is for local HTTP development only. The Render Blueprint enables secure cookies for HTTPS.

### 3. Start the application

```powershell
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). The `/health` endpoint checks that the application can reach its configured database.

The application requires both `DATABASE_URL` and `FLASK_SECRET_KEY`; it will stop with an error if either is missing. It does not use a local SQLite database. SQLite support is limited to isolated tests.

## Deploy to Render with Neon

The repository includes `render.yaml` for a Render Blueprint deployment. Render provides an `onrender.com` service URL; a custom domain is optional and configured separately.

### 1. Push the project to GitHub

Create a private GitHub repository, then run these commands from the project directory:

```powershell
git status --short
```

Check that `.env`, database files, backups, `secret.key`, `mail_config.json`, and personal uploads are not staged. Then commit and push:

```powershell
git add .
git status --short
git commit -m "Prepare Job Finder for deployment"
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

Replace the example repository URL. If `origin` is already configured, do not add it a second time. Never put a GitHub access token in the remote URL.

### 2. Create the Render service

1. In Render, choose **New → Blueprint** and connect the GitHub repository.
2. Review and deploy the service defined in `render.yaml`.
3. In the Render service's environment settings, set `DATABASE_URL` to your Neon PostgreSQL connection string. The Blueprint generates `FLASK_SECRET_KEY` and sets `COOKIE_SECURE=true`; keep the generated secret stable.
4. After deployment, open `https://YOUR-SERVICE.onrender.com/health`. Then sign in and check an existing account, profile, CV, picture, saved jobs, and a new search.

The existing project data was migrated to Neon. Do not point a new deployment at a different or empty database if you expect to see that data.

Render's free service may sleep while idle, making the first request slower. A restart can interrupt an active search. Free-plan limits can change; check Render and Neon for current quotas and policies.

## Optional email for password reset

Without SMTP configuration, reset codes are printed to the application log. For a deployed app, configure SMTP so reset codes can be delivered by email.

For local use, copy `mail_config.example.json` to the ignored `mail_config.json` and enter your SMTP settings. For Render, use environment variables instead:

| Variable | Description |
|---|---|
| `JOBFINDER_SMTP_HOST` | SMTP server hostname |
| `JOBFINDER_SMTP_PORT` | SMTP port, commonly `587` or `465` |
| `JOBFINDER_SMTP_USER` | SMTP account username |
| `JOBFINDER_SMTP_PASSWORD` | SMTP password or provider app password |
| `JOBFINDER_SMTP_FROM` | Optional sender name and email address |

Never commit SMTP credentials or `mail_config.json`.

## Tests

The test database is isolated from the Neon database. The regular application still requires Neon; the tests explicitly enable SQLite only for their own test runs.

```powershell
python tests/test_backend.py
python tests/test_db_integrity.py
```

The mobile browser tests require Playwright and Chromium:

```powershell
python -m pip install playwright
python -m playwright install chromium
python tests/test_mobile.py
```

## Data and security

- Neon stores account records, profiles, CVs, profile pictures, settings, and job data. Passwords are stored as hashes.
- Treat CVs and profile information as private. Use a private database project and protect its connection string.
- `.env`, local database files, backups, `secret.key`, SMTP configuration, and personal avatar uploads are excluded by `.gitignore`.
- The local SQLite database and backups are legacy recovery copies; they are not used by normal local or Render runs.
- The database may contain archived legacy records. Keep backups before making manual database changes.

## Limitations

- Job sites can change their pages, block automated requests, or restrict automated access. Respect each site's terms and use reasonable search frequency.
- Some sources provide limited job descriptions, which can reduce skill-based matching.
- CV analysis works best with PDFs that contain selectable text; image-only scans may not be readable.
- A free hosting plan may sleep or restart, and in-progress searches can be interrupted.
