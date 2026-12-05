<h1 align="center">Job Finder</h1>

<p align="center">
  Search Bangladeshi job sites for <b>any profession</b>, rank every job by how well it fits you,<br>
  and keep track of what you applied to.
</p>

<p align="center">
  <a href="https://job-finder-8t4j.onrender.com/"><b>Live demo</b></a> ·
  <a href="#getting-started">Setup</a> ·
  <a href="#features">Features</a> ·
  <a href="#testing">Tests</a>
</p>

<p align="center">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white">
  <img alt="Flask" src="https://img.shields.io/badge/Flask-3.x-000000?logo=flask&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white">
  <img alt="No API key needed" src="https://img.shields.io/badge/API%20key-not%20needed-14634C">
  <img alt="Responsive" src="https://img.shields.io/badge/UI-responsive%20%7C%20dark%20mode-14634C">
</p>

<p align="center">
  <img src="docs/screenshots/jobs-desktop.png" alt="Job Finder: compact search bar, recommended job titles, and ranked results" width="880">
</p>

> Live demo: **https://job-finder-8t4j.onrender.com/**
> It is a public instance. If it has been idle, the first page can take a moment to wake up. Please do not upload sensitive documents to it; run your own copy (see [Getting started](#getting-started)) for private use.

---

## About the project

Looking for a job in Bangladesh usually means opening BDJobs, LinkedIn and several other sites, typing the same job title again and again, and losing track of where you already applied.

**Job Finder does that in one place.** You type any job title (or skills) and a location, or upload your CV and let the app suggest titles that fit you. It searches several job sites at once, scores every job against what you are looking for, explains the score in a line, and remembers which jobs you saved, ignored or applied to.

It is not limited to IT. It understands CVs and jobs in 19 professional fields, from software and data to garments and textile, accounting, engineering, healthcare, teaching and more. And you can always type a job title it has never heard of.

## Benefits

- **One search instead of many.** Several job sites are searched with one tap.
- **Works for any profession.** Merchandiser, accountant, nurse, civil engineer, graphic designer, developer... or something rare. Any title can be searched.
- **Personal recommendations from your CV.** Upload a PDF and get job titles that fit your degree, experience level and skills, each with a reason. No two users get the same list.
- **Better ranking, with reasons.** Jobs are scored by meaning, not exact words, so "Associate Software Developer" matches a search for "Junior Software Engineer". Each job says why it scored what it did.
- **Never apply twice.** Applied jobs get a dated stamp, and the same job found on another site is flagged.
- **Results come first.** The search form is compact, so your jobs start near the top of the page on desktop, tablet and phone.
- **Private and free.** Run it on your own computer. No paid service, no external AI, no API key. Your CV and data stay in your own SQLite file.

## Features

**Search**
- Any job title, any skills, any location, entered the way you like (chips with an Add button, comma, or Enter). Works with phone keyboards.
- Job titles are suggested while you type, from a catalogue of about 200 titles across 19 fields. Anything else you type is searched as written.
- Sources: BDJobs, LinkedIn, MyJobs, Skill.Jobs, NextJobz and eJobs BD, plus **any site you add** with a URL template (`{keyword}` and `{location}`).
- Live progress per site. A site that fails is skipped and the rest continue.

**CV understanding and recommendations**
- Reads a PDF CV (stored in the database, 5 MB limit): education and degree subject, experience level, skills, titles you already held, projects and training.
- Recommends job titles with a reason and the matching skills. Add one, add all, remove the ones you do not want, or bring them back.
- Fully local and rule based. No network and no paid API.

**Matching**
- Each job gets a 0 to 100 score from five parts:

  | Part | Weight | What it checks |
  |---|---|---|
  | Title | 45 | How close the job title is to a title you search (by meaning) |
  | Skills | 25 | How many of your skills appear in the job text |
  | Field | 15 | Is the job in the same professional field as you |
  | Seniority | 10 | Does the level suit you (a senior post scores lower for a fresher) |
  | Location | 5 | Does the place match |

- A part that cannot be checked (for example a job with no description) is left out, not punished. A stray keyword cannot make an unrelated job look good.

**Tracking**
- New, Saved, Applied and Ignored lists. Marking a job as applied stamps it with the date.
- Closing deadlines turn red ("Closes in 2 days").

**Accounts**
- Sign up, log in, 30-day sessions, profile page with picture, change password.
- Forgot password: a 6-digit code by email, valid for 10 minutes.
- Every account is separate: its own CV, skills, recommendations and jobs.

**Design**
- Responsive from 320px phones to wide desktops, light and dark mode, touch-friendly controls.

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/recommendations.png" alt="Recommended job titles with reasons"><br><sub>Recommended titles, each with a reason from the CV</sub></td>
    <td width="50%"><img src="docs/screenshots/jobs-dark.png" alt="Dark mode"><br><sub>Dark mode</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/applied-stamp.png" alt="Applied jobs carry a dated stamp"><br><sub>Applied jobs are stamped with the date</sub></td>
    <td width="50%" align="center"><img src="docs/screenshots/jobs-mobile.png" alt="Phone layout" width="240"><br><sub>Phone layout</sub></td>
  </tr>
</table>

<sub>Screenshots use sample data and fictional companies.</sub>

## Technology

| Layer | What is used |
|---|---|
| Language | Python 3.10+ |
| Backend | [Flask](https://flask.palletsprojects.com/) (routes, sessions, JSON API), background thread for searches |
| Database | SQLite (accounts, profiles, CVs, jobs, settings), migrates older databases automatically |
| CV reading | [pypdf](https://pypi.org/project/pypdf/) + a rule-based analyzer (`cv_analyzer.py`, `recommender.py`, `knowledge.py`) |
| Job collection | [python-jobspy](https://pypi.org/project/python-jobspy/) (BDJobs), `requests` + BeautifulSoup (LinkedIn public search and generic sites), optional [Playwright](https://playwright.dev/python/) for JavaScript-only sites |
| Frontend | Plain HTML, CSS and JavaScript (no framework), Jinja templates |
| Design | CSS custom properties for light/dark themes, fonts Literata, Source Sans 3 and Hind Siliguri (Bengali) |
| Email | `smtplib` over SMTP (for password reset codes) |
| Tests | Python test scripts, Playwright for phone and tablet emulation |

## How it works

```
Search Jobs  ->  titles + skills + location are saved for your account
             ->  every enabled site is searched in a background thread (progress is polled by the page)
             ->  each job is scored by matcher.py and stored with a short "why"
             ->  results appear in New; you move jobs to Saved, Applied or Ignored

Upload CV    ->  pypdf extracts the text, cv_analyzer.py finds education, level, skills and field(s)
             ->  recommender.py turns that into job titles with reasons
             ->  the CV (PDF + text) is stored in your account
```

## Getting started

### Requirements
- Python **3.10 or newer** (the BDJobs library needs it)
- `pip`, and Git if you want to clone the repository

### Install and run

```bash
git clone https://github.com/<your-username>/job-finder.git
cd job-finder

python -m venv .venv
# Windows:        .venv\Scripts\activate
# macOS / Linux:  source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000**, choose **Create account**, then log in.

> On Windows you can also double-click `start.bat`. On macOS and Linux run `sh start.sh`.

### First use
1. Create an account and log in.
2. Type a job title (any title), optionally a location, then tap **Search Jobs**.
3. Optional: open **Recommended Job Titles Based on Your CV** and upload a PDF CV. Tap a suggestion to add it.
4. Use **Skills** and **Sites** under the search bar to edit your skills or switch job sites on and off.

### Optional: email for "Forgot password"
Without email set up, the 6-digit code is printed in the terminal where the app runs. That is fine on your own computer. To receive it by email (Gmail example):

1. Turn on 2-Step Verification in your Google account and create an app password (https://myaccount.google.com/apppasswords).
2. Copy `mail_config.example.json` to `mail_config.json` and fill it in.
3. Check it: `python send_test_mail.py you@example.com`
4. Restart the app.

### Optional: sites that need JavaScript
Skill.Jobs and NextJobz load their jobs with JavaScript.

```bash
pip install playwright
playwright install chromium
```

## Configuration

| Setting | Where | Purpose |
|---|---|---|
| SMTP host, port, user, password, from | `mail_config.json`, or environment variables `JOBFINDER_SMTP_HOST`, `JOBFINDER_SMTP_PORT`, `JOBFINDER_SMTP_USER`, `JOBFINDER_SMTP_PASSWORD`, `JOBFINDER_SMTP_FROM` | Send password reset codes |
| `secret.key` | Created automatically on first run | Signs login cookies. Keep it private |
| `jobs.db` | Created automatically on first run | All data. Back it up |

Add or change job sites in the app (**Sites** under the search bar). To teach the app a new profession, add a `field(...)` block to `knowledge.py`.

## Project structure

```
app.py                 Flask app: pages, auth, API, background search
db.py                  SQLite schema, migrations, helpers
cv_analyzer.py         Reads a CV: education, experience level, skills, field
recommender.py         Job title recommendations and type-ahead
matcher.py             Job scoring and the "why" explanation
knowledge.py           19 professional fields (keywords, skills, roles)
scrapers.py            BDJobs (jobspy), LinkedIn, generic site scraper
cv_parser.py           PDF text extraction (compatibility layer)
mailer.py              SMTP sending for reset codes
send_test_mail.py      Check your email settings
templates/             Pages: base, login/sign up, jobs, profile
static/css/app.css     Design tokens and components
static/js/             dashboard.js, auth.js, profile.js, common.js
tests/                 test_backend.py, test_mobile.py, mock_server.py, sample_cvs/
docs/screenshots/      Images used in this README
```

## Testing

```bash
python tests/test_backend.py     # 53 checks, no internet needed, uses a temporary database
python tests/test_mobile.py      # 108 checks on emulated phones and tablets (needs Playwright)
```

They cover signup and login, password reset, CV upload for CSE, BBA, textile and accounting profiles, custom titles, skills and location together, separate accounts, upgrading an older database, touch-device search, and a check that nothing scrolls sideways. See [TESTING.md](TESTING.md) for the full checklist.

## Deployment notes

The app is a standard WSGI app, so it runs on hosts such as Render with a production server:

```bash
pip install gunicorn
gunicorn app:app
```

Things to know before deploying publicly:

- **Storage.** Data lives in a SQLite file (`jobs.db`) next to the app. On hosts with an ephemeral disk (for example Render's free plan) it is reset on every restart or deploy. Attach a persistent disk, or the accounts, CVs and jobs will be lost. The same applies to `secret.key`, whose loss logs everyone out.
- **Email.** Configure the SMTP environment variables. Otherwise reset codes are only written to the server log.
- **HTTPS.** Serve over HTTPS.
- **Job sites.** Some sites limit or block requests from cloud servers. A search that works on your own computer may return fewer jobs when hosted.

## Security and privacy

- Passwords are hashed (PBKDF2-SHA256). Login is limited to 5 failed attempts per 10 minutes.
- Sessions use signed, HTTP-only cookies. Changing or resetting a password signs out other browsers.
- Reset codes are stored hashed, expire after 10 minutes and allow 5 tries.
- Uploads are checked by content (PDF for CVs, JPG, PNG or WebP for pictures), not only by file name.
- Each user can only read their own CV, picture, jobs and settings.
- **Do not commit** `jobs.db`, `secret.key`, `mail_config.json` or `uploads/`. The included `.gitignore` excludes them.

## Limitations

- Websites change their pages. When a site returns 0 jobs, its status turns amber or red, and **Details** shows why.
- LinkedIn and some sites give no job description, so skills cannot be checked there.
- CVs must be PDFs with selectable text. A scanned image of a CV cannot be read.
- Recommendations are rule based. A profession outside the 19 built-in fields only gets titles written in the CV itself, but typing any title always works.
- Automated access may be restricted by the terms of some job sites. Keep the number of pages low and do not search constantly.
- Not affiliated with BDJobs, LinkedIn, MyJobs, Skill.Jobs, NextJobz or eJobs BD.

## Roadmap ideas

- Daily automatic searches with email or Telegram alerts for new matches
- Cover letters tailored to each job
- Persistent hosted storage (PostgreSQL) for public deployments
- More job sites and more professional fields

## Author

Built by **SK Shamiul Islam** · [GitHub](https://github.com/skshamiul7)
