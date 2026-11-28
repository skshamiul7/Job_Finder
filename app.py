import hashlib, hmac, io, json, os, re, secrets, threading, time, webbrowser
from urllib.parse import quote
from datetime import timedelta
from functools import wraps
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().with_name(".env"))

from flask import Flask, jsonify, redirect, render_template, request, send_file, session

import cv_analyzer, cv_parser, db, mailer, matcher, recommender, scrapers

app = Flask(__name__)


def _secret():
    """Require a private stable cookie-signing key from the environment."""
    configured = os.environ.get("FLASK_SECRET_KEY", "").strip()
    if not configured:
        raise RuntimeError("Set FLASK_SECRET_KEY in the project .env file or deployment environment.")
    return configured


app.secret_key = _secret()
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "").lower() == "true",
                  PERMANENT_SESSION_LIFETIME=timedelta(days=30),
                  MAX_CONTENT_LENGTH=8 * 1024 * 1024)
db.init()
AVATAR_DIR = os.path.join("uploads", "avatars")
os.makedirs(AVATAR_DIR, exist_ok=True)


@app.get("/health")
def health():
    with db.conn() as c:
        c.execute("SELECT 1").fetchone()
    return jsonify(ok=True)


def import_old_cv_files():
    """Versions 2.2 and 2.3 kept the CV as uploads/cv_<id>.pdf. Move those into the database."""
    with db.conn() as c:
        ids = [r["id"] for r in c.execute("SELECT id FROM users")]
    for i in ids:
        p = os.path.join("uploads", f"cv_{i}.pdf")
        if os.path.exists(p) and not db.cv_meta(i):
            try:
                with open(p, "rb") as f:
                    data = f.read()
                db.save_cv(i, "CV.pdf", data, cv_parser.extract_text(io.BytesIO(data)))
                os.remove(p)
            except Exception as e:
                print(f"[cv] could not import {p}: {e}")


import_old_cv_files()

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ====================================================================== auth helpers
def pv(user):
    """Short fingerprint of the current password. If the password changes, old sessions stop working."""
    return hashlib.sha256(user["pw_hash"].encode()).hexdigest()[:16]


def login_required(f):
    @wraps(f)
    def wrapper(*a, **k):
        uid = session.get("uid")
        u = db.user_by_id(uid) if uid else None
        if not u or session.get("pv") != pv(u):
            session.clear()
            if request.path.startswith("/api/"):
                return jsonify(error="Please log in again."), 401
            return redirect("/login")
        return f(*a, **k)
    return wrapper


def uid():
    return session["uid"]


@app.context_processor
def inject_user():
    u = db.user_by_id(session["uid"]) if session.get("uid") else None
    if not u or session.get("pv") != pv(u):
        return {"me": None, "theme": ""}
    theme = db.get(u["id"], "theme")
    name = db.get_profile(u["id"]).get("full_name") or u["email"].split("@")[0]
    return {"me": {"name": name, "email": u["email"], "initial": (name[:1] or "?").upper(),
                   "avatar": avatar_url(u["id"])}, "theme": theme if theme in ("light", "dark") else ""}


def avatar_url(user_id):
    fn, v = db.get_avatar(user_id)
    return f"/api/profile/avatar?v={v}" if fn else ""


@app.errorhandler(413)
def too_big(_):
    return jsonify(error="That file is too large."), 413


FAILS = {}   # simple brute-force guard: key -> [count, first_time]


def locked(key):
    n, t = FAILS.get(key, [0, 0])
    if n >= 5 and time.time() - t < 600:
        return True
    if time.time() - t >= 600:
        FAILS.pop(key, None)
    return False


def fail(key):
    n, t = FAILS.get(key, [0, time.time()])
    FAILS[key] = [n + 1, t]


# ====================================================================== pages
@app.get("/")
@login_required
def index():
    return render_template("index.html", active="jobs")


@app.get("/profile")
@login_required
def profile_page():
    return render_template("profile.html", active="profile")


@app.get("/login")
@app.get("/signup")
@app.get("/forgot")
def auth_page():
    u = db.user_by_id(session["uid"]) if session.get("uid") else None
    if u and session.get("pv") == pv(u):
        return redirect("/")
    mode = {"/signup": "signup", "/forgot": "forgot"}.get(request.path, "login")
    return render_template("auth.html", mode=mode)


# ====================================================================== auth api
@app.post("/api/auth/signup")
def signup():
    d = request.get_json(silent=True) or {}
    name = str(d.get("name", "")).strip()[:80]
    email = str(d.get("email", "")).strip().lower()
    pw = str(d.get("password", ""))
    if not name: return jsonify(error="Please enter your full name."), 400
    if not EMAIL_RE.match(email) or len(email) > 120: return jsonify(error="Please enter a valid email address."), 400
    if len(pw) < 8: return jsonify(error="Password must be at least 8 characters."), 400
    if pw != str(d.get("confirm", pw)): return jsonify(error="The two passwords do not match."), 400
    try:
        new_id = db.create_user(email, pw, name)
    except db.IntegrityError:
        return jsonify(error="An account with this email already exists. Please log in instead."), 409
    # Account is saved. The user must now log in; no session is started here.
    return jsonify(ok=True, next="/login?registered=1&email=" + quote(email))


@app.post("/api/auth/login")
def login():
    d = request.get_json(silent=True) or {}
    email = str(d.get("email", "")).strip().lower()
    key = f"{email}|{request.remote_addr}"
    if locked(key):
        return jsonify(error="Too many attempts. Please wait a few minutes and try again."), 429
    u = db.user_by_email(email)
    if not u or not db.check_password(u, str(d.get("password", ""))):
        fail(key)
        return jsonify(error="Incorrect email or password."), 401
    FAILS.pop(key, None)
    session.clear()
    session["uid"], session["pv"] = u["id"], pv(u)
    session.permanent = True
    db.touch_login(u["id"])
    return jsonify(ok=True, next="/")


@app.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@app.post("/api/auth/password")
@login_required
def change_password():
    d = request.get_json(silent=True) or {}
    u = db.user_by_id(uid())
    if not db.check_password(u, str(d.get("current", ""))):
        return jsonify(error="Your current password is incorrect."), 400
    new = str(d.get("new", ""))
    if len(new) < 8: return jsonify(error="New password must be at least 8 characters."), 400
    if new != str(d.get("confirm", new)): return jsonify(error="The two new passwords do not match."), 400
    db.set_password(uid(), new)
    session["pv"] = pv(db.user_by_id(uid()))      # keep this browser logged in
    return jsonify(ok=True)


# ---- forgot password: a 6-digit code by email, then a new password
RESET_LAST = {}        # email -> times a code was requested (in-memory limit)


def otp_hash(user_id, code):
    return hmac.new(app.secret_key.encode(), f"{user_id}:{code}".encode(), hashlib.sha256).hexdigest()


@app.post("/api/auth/forgot")
def forgot():
    email = str((request.get_json(silent=True) or {}).get("email", "")).strip().lower()
    if not EMAIL_RE.match(email):
        return jsonify(error="Enter the email address you signed up with."), 400
    now = time.time()
    hist = [t for t in RESET_LAST.get(email, []) if now - t < 3600]
    if hist and now - hist[-1] < 60:
        return jsonify(error=f"Please wait {int(60 - (now - hist[-1])) + 1} seconds before asking for another code."), 429
    if len(hist) >= 5:
        return jsonify(error="Too many codes requested. Please try again in an hour."), 429
    RESET_LAST[email] = hist + [now]
    configured = mailer.configured()
    u = db.user_by_email(email)
    if u:                                   # same answer whether or not the account exists
        code = f"{secrets.randbelow(10 ** 6):06d}"
        db.reset_create(u["id"], otp_hash(u["id"], code), int(now) + 600, int(now))
        body = (f"Your Job Finder code is {code}\n\nIt works for 10 minutes. "
                "If you did not ask to reset your password, you can ignore this email.")
        if configured:
            try:
                mailer.send(email, "Your Job Finder code", body)
            except Exception as e:
                print(f"[mail] could not send to {email}: {e}")
                return jsonify(error="We could not send the email. Check the email settings (see the README)."), 502
        else:
            print(f"\n[mail not set up] Password reset code for {email}: {code}\n")
    return jsonify(ok=True, mail="sent" if configured else "console")


@app.post("/api/auth/reset")
def reset_password():
    d = request.get_json(silent=True) or {}
    email, code = str(d.get("email", "")).strip().lower(), str(d.get("code", "")).strip()
    new = str(d.get("new", ""))
    if not re.fullmatch(r"\d{6}", code): return jsonify(error="The code has 6 digits."), 400
    if len(new) < 8: return jsonify(error="Password must be at least 8 characters."), 400
    if new != str(d.get("confirm", new)): return jsonify(error="The two passwords do not match."), 400
    bad = (jsonify(error="That code is not right or has expired. Check the email, or ask for a new code."), 400)
    u = db.user_by_email(email)
    if not u:
        return bad
    result = db.complete_password_reset(u["id"], otp_hash(u["id"], code), new, int(time.time()))
    if result == "locked":
        return jsonify(error="Too many wrong codes. Please ask for a new code."), 429
    if result != "ok":
        return bad
    FAILS.pop(f"{email}|{request.remote_addr}", None)
    return jsonify(ok=True, next="/login?reset=1&email=" + quote(email))


# ====================================================================== profile api
@app.get("/api/profile")
@login_required
def get_profile():
    u = db.user_by_id(uid())
    with db.conn() as c:
        counts = {r["status"]: r["n"] for r in c.execute(
            "SELECT status, COUNT(*) n FROM jobs WHERE user_id=? GROUP BY status", (uid(),))}
    return jsonify(profile=db.get_profile(uid()), email=u["email"], member_since=(u["created_at"] or "")[:10],
                   counts=counts, skills=db.get(uid(), "cv_skills"), avatar=avatar_url(uid()), cv=db.cv_meta(uid()))


@app.post("/api/profile")
@login_required
def save_profile():
    d = request.get_json(silent=True) or {}
    if not str(d.get("full_name", "")).strip():
        return jsonify(error="Full name cannot be empty."), 400
    db.save_profile(uid(), d)
    return jsonify(ok=True)


# ---- profile picture
AVATAR_TYPES = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}


def sniff_image(b):
    if b[:3] == b"\xff\xd8\xff": return "jpg"
    if b[:8] == b"\x89PNG\r\n\x1a\n": return "png"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP": return "webp"
    return None


def remove_avatar_files(user_id):
    for ext in AVATAR_TYPES:
        p = os.path.join(AVATAR_DIR, f"{user_id}.{ext}")
        if os.path.exists(p): os.remove(p)


@app.get("/api/profile/avatar")
@login_required
def get_avatar():
    fn, _ = db.get_avatar(uid())
    if not fn:
        return ("", 404)
    data = db.avatar_file(uid())
    if data:
        file_obj = io.BytesIO(data)
    else:
        path = os.path.join(AVATAR_DIR, os.path.basename(fn))
        if not os.path.isfile(path):
            return ("", 404)
        file_obj = path
    resp = send_file(file_obj, mimetype=AVATAR_TYPES.get(fn.rsplit(".", 1)[-1], "image/jpeg"))
    resp.headers["Cache-Control"] = "private, max-age=86400"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


@app.post("/api/profile/avatar")
@login_required
def upload_avatar():
    f = request.files.get("avatar")
    if not f: return jsonify(error="No picture received."), 400
    data = f.stream.read(2 * 1024 * 1024 + 1)
    if len(data) > 2 * 1024 * 1024: return jsonify(error="Picture is too large (max 2 MB)."), 400
    ext = sniff_image(data)
    if not ext: return jsonify(error="Please choose a JPG, PNG or WebP image."), 400
    remove_avatar_files(uid())
    with open(os.path.join(AVATAR_DIR, f"{uid()}.{ext}"), "wb") as out:
        out.write(data)
    db.set_avatar(uid(), f"{uid()}.{ext}", str(int(time.time())), data)
    return jsonify(ok=True, avatar=avatar_url(uid()))


@app.post("/api/profile/avatar/remove")
@login_required
def delete_avatar():
    remove_avatar_files(uid())
    db.set_avatar(uid(), "", "", None)
    return jsonify(ok=True)


# ====================================================================== settings / cv
def clean_sources(src):
    out = []
    for s in src if isinstance(src, list) else []:
        url = str(s.get("url", "")).strip()
        if not url.startswith(("http://", "https://")): continue
        sid = re.sub(r"[^a-z0-9_-]", "", str(s.get("id") or s.get("name", "")).lower()) or "site"
        out.append({"id": sid, "name": str(s.get("name") or sid)[:40],
                    "type": s.get("type") if s.get("type") in scrapers.SCRAPERS else "generic",
                    "url": url, "render": bool(s.get("render")), "filter": bool(s.get("filter", True)),
                    "link_pattern": str(s.get("link_pattern", ""))[:120], "enabled": bool(s.get("enabled"))})
    return out


def clean_list(items, limit=40, maxlen=80):
    """A list of short texts: trimmed, split on commas/semicolons, no empty items, no duplicates (any capitalisation)."""
    out, seen = [], set()
    for item in items if isinstance(items, list) else []:
        for part in re.split(r"[;\n,]", str(item)):
            part = re.sub(r"\s+", " ", part).strip(" ,;")[:maxlen]
            if part and part.lower() not in seen:
                seen.add(part.lower()); out.append(part)
            if len(out) >= limit:
                return out
    return out


@app.get("/api/settings")
@login_required
def get_settings():
    return jsonify({k: db.get(uid(), k) for k in db.DEFAULTS})


@app.post("/api/settings")
@login_required
def set_settings():
    for k, v in (request.get_json(silent=True) or {}).items():
        if k not in db.DEFAULTS: continue
        if k == "sources": v = clean_sources(v)
        if k == "pages": v = max(1, min(5, int(v or 1)))
        if k in ("keywords", "dismissed", "legacy_keywords"): v = clean_list(v)
        if k == "cv_skills": v = clean_list(v, 60, 40)
        if k == "location": v = str(v).strip()[:60]
        if k == "theme": v = v if v in ("light", "dark", "system") else "system"
        db.put(uid(), k, v)
    return jsonify(ok=True)


@app.get("/api/cv")
@login_required
def cv_info():
    return jsonify(cv=db.cv_meta(uid()))


@app.post("/api/cv")
@login_required
def upload_cv():
    f = request.files.get("cv")
    if not f: return jsonify(error="No file received."), 400
    data = f.stream.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024: return jsonify(error="That CV is larger than 5 MB."), 400
    if data[:5] != b"%PDF-": return jsonify(error="Please upload a PDF file."), 400
    try:
        text = cv_parser.extract_text(io.BytesIO(data))
        analysis = cv_analyzer.analyze(text)
    except Exception:
        return jsonify(error="Could not read this PDF. Try exporting it again."), 400
    name = os.path.basename((f.filename or "CV.pdf").replace("\\", "/"))[:120] or "CV.pdf"
    db.save_cv(uid(), name, data, text)
    db.put(uid(), "cv_skills", analysis["skills"])
    db.put(uid(), "dismissed", [])                       # a new CV means fresh recommendations
    warning = ""
    if len(text.strip()) <= 40:
        warning = "This PDF has no readable text (it may be a scan), so nothing could be detected. You can still type any job title and skills."
    elif not analysis["fields"] and not analysis["skills"]:
        warning = "We could not tell which profession this CV is for. You can still type any job title and skills."
    return jsonify(skills=analysis["skills"], cv=db.cv_meta(uid()), warning=warning)


@app.get("/api/cv/file")
@login_required
def cv_download():
    row = db.cv_file(uid())
    if not row: return ("", 404)
    return send_file(io.BytesIO(row[1]), mimetype="application/pdf", as_attachment=True, download_name=row[0])


@app.post("/api/cv/remove")
@login_required
def cv_remove():
    db.delete_cv(uid())
    return jsonify(ok=True)


# ---- what we understand about this user (CV + profile page), and the job titles that follow from it
ANALYSIS = {}


def profile_inputs(user_id):
    p = db.get_profile(user_id)
    return {k: p.get(k, "") for k in ("headline", "education", "summary", "experience")}


def get_analysis(user_id):
    text, prof = db.cv_text(user_id), profile_inputs(user_id)
    key = hashlib.md5((text + json.dumps(prof, sort_keys=True)).encode()).hexdigest()
    hit = ANALYSIS.get(user_id)
    if hit and hit[0] == key:
        return hit[1]
    a = cv_analyzer.analyze(text, prof)
    ANALYSIS[user_id] = (key, a)
    return a


@app.get("/api/recommendations")
@login_required
def recommendations():
    a = get_analysis(uid())
    dismissed = {x.lower() for x in db.get(uid(), "dismissed")}
    have = {x.lower() for x in db.get(uid(), "keywords")}
    titles = []
    for r in recommender.recommend(a):
        if r["title"].lower() in dismissed: continue
        titles.append({**r, "added": r["title"].lower() in have})
    prof = profile_inputs(uid())
    return jsonify(titles=titles, summary=recommender.summary(a), has_cv=bool(db.cv_meta(uid())),
                   has_profile=any(prof[k] for k in ("headline", "education", "summary")), dismissed=len(dismissed))


@app.post("/api/recommendations/dismiss")
@login_required
def dismiss_recommendation():
    title = clean_list([(request.get_json(silent=True) or {}).get("title", "")])
    if title:
        db.put(uid(), "dismissed", clean_list(db.get(uid(), "dismissed") + title, 200))
    return jsonify(ok=True)


@app.post("/api/recommendations/restore")
@login_required
def restore_recommendations():
    db.put(uid(), "dismissed", [])
    return jsonify(ok=True)


@app.get("/api/suggestions")                              # older name, same answer
@login_required
def suggestions():
    return jsonify(titles=[{"title": r["title"], "why": r["why"]} for r in recommender.recommend(get_analysis(uid()))])


@app.get("/api/titles")
@login_required
def title_search():
    """Type-ahead for the job title box: titles from the user's own CV first, then the wide built-in catalogue."""
    q = request.args.get("q", "").strip()
    out, seen = [], set()
    if q:
        for r in recommender.recommend(get_analysis(uid())):
            if q.lower() in r["title"].lower():
                out.append({"title": r["title"], "field": r["field"], "cv": True}); seen.add(r["title"].lower())
        out += [{**x, "cv": False} for x in recommender.search_titles(q, 10) if x["title"].lower() not in seen]
    return jsonify(titles=out[:8])


@app.get("/api/skills")
@login_required
def skill_search():
    return jsonify(titles=recommender.search_skills(request.args.get("q", ""), db.get(uid(), "cv_skills")))


# ====================================================================== search (runs in background, per user)
LOCK = threading.Lock()
STATES = {}
MAX_QUERIES = 10


def new_state():
    return {"running": False, "done": True, "added": 0, "total": 0, "finished": 0, "sites": [], "log": []}


def rescore_user(user_id, prof):
    """Re-rate the jobs still on the user's lists (new and saved) so old results follow the current search."""
    with db.conn() as c:
        rows = c.execute("SELECT id, title, snippet, location FROM jobs WHERE user_id=? AND status IN ('new','saved')",
                         (user_id,)).fetchall()
        updates = []
        for r in rows:
            sc, why = matcher.score_job(dict(r), prof)
            updates.append((sc, why, r["id"], user_id))
        c.executemany("UPDATE jobs SET score=?, why=? WHERE id=? AND user_id=?", updates)


def run_search(user_id):
    titles, skills, loc = db.get(user_id, "keywords"), db.get(user_id, "cv_skills"), db.get(user_id, "location")
    pages = int(db.get(user_id, "pages"))
    queries = titles[:MAX_QUERIES] or skills[:3]          # job titles first; with no title, search by the top skills
    analysis = get_analysis(user_id)
    prof = matcher.build_profile(titles, skills, loc, analysis if analysis["has_text"] else None)
    sites = [s for s in db.get(user_id, "sources") if s.get("enabled")]
    recs = [{"name": s["name"], "status": "waiting", "found": 0, "new": 0, "error": ""} for s in sites]
    with LOCK:
        STATES[user_id] = {**new_state(), "running": True, "done": False, "total": len(sites), "sites": recs}
    state = STATES[user_id]
    if len(titles) > MAX_QUERIES:
        state["log"].append(f"Searching the first {MAX_QUERIES} of your {len(titles)} job titles to keep the search fast.")

    for site, rec in zip(sites, recs):
        def log(msg, rec=rec):
            with LOCK:
                state["log"] = (state["log"] + [msg])[-80:]
                if msg.strip().startswith("!") and not rec["error"]:
                    rec["error"] = msg.strip().lstrip("! ").strip()[:200]
        rec["status"] = "running"
        log(f"=== {site['name']} ===")
        try:
            jobs = scrapers.SCRAPERS[site["type"]]({**site, "skills": skills}, queries, loc, pages, log)
            rec["status"] = "done" if jobs else "empty"
        except Exception as e:
            log(f"  ! {site['name']} failed: {e}")
            rec["error"] = rec["error"] or str(e)[:200]
            rec["status"], jobs = "failed", []
        added = 0
        with db.conn() as c:
            for j in jobs:
                j["score"], j["why"] = matcher.score_job(j, prof)
                j["uid"] = user_id
                cur = c.execute("""INSERT INTO jobs
                    (user_id,source,title,company,location,deadline,posted,url,snippet,score,why)
                    VALUES(:uid,:source,:title,:company,:location,:deadline,:posted,:url,:snippet,:score,:why)
                    ON CONFLICT(user_id,url) DO NOTHING""", j)
                added += cur.rowcount
        log(f"  {site['name']}: {len(jobs)} found, {added} new")
        with LOCK:
            rec["found"], rec["new"] = len(jobs), added
            state["added"] += added
            state["finished"] += 1
    try:
        rescore_user(user_id, prof)
    except Exception as e:
        print(f"[search] could not re-rate older jobs: {e}")
    with LOCK:
        state.update(running=False, done=True)


@app.post("/api/search")
@login_required
def search():
    """Body (all optional): {titles: [...], skills: [...], location: "..."}. They are saved, then used for the search.
    Without a body the saved search is used."""
    d = request.get_json(silent=True) or {}
    if "titles" in d: db.put(uid(), "keywords", clean_list(d["titles"]))
    if "skills" in d: db.put(uid(), "cv_skills", clean_list(d["skills"], 60, 40))
    if "location" in d: db.put(uid(), "location", str(d["location"]).strip()[:60])
    if not db.get(uid(), "keywords") and not db.get(uid(), "cv_skills"):
        return jsonify(started=False, error="Enter a job title or at least one skill to search."), 400
    if not any(s.get("enabled") for s in db.get(uid(), "sources")):
        return jsonify(started=False, error="Turn on at least one job site first."), 400
    with LOCK:
        if STATES.get(uid(), new_state())["running"]:
            return jsonify(started=False, msg="A search is already running.")
        STATES[uid()] = {**new_state(), "running": True, "done": False}
    threading.Thread(target=run_search, args=(uid(),), daemon=True).start()
    return jsonify(started=True)


@app.get("/api/search/status")
@login_required
def status():
    with LOCK:
        return jsonify(STATES.get(uid(), new_state()))


# ====================================================================== jobs
def norm(s):
    return re.sub(r"[^a-z0-9]+", "", (s or "").lower())


@app.get("/api/jobs")
@login_required
def jobs():
    st = request.args.get("status", "new")
    if st not in ("new", "saved", "applied", "ignored"):
        return jsonify(error="Unknown job status."), 400
    paginated = "limit" in request.args or "offset" in request.args
    try:
        limit = int(request.args.get("limit", "100" if paginated else "500"))
        offset = int(request.args.get("offset", "0"))
        min_score = int(request.args.get("min_score", "0"))
    except ValueError:
        return jsonify(error="Invalid pagination or match filter."), 400
    if limit < 1 or (paginated and limit > 100) or offset < 0 or offset > 100000 or min_score < 0 or min_score > 100:
        return jsonify(error="Pagination and match filters are out of range."), 400
    q = request.args.get("q", "").strip()[:120]
    source = request.args.get("source", "").strip()[:60]
    sort = request.args.get("sort", "score")
    if sort not in ("score", "new"):
        return jsonify(error="Unknown job sort."), 400
    where, params = ["user_id=?", "status=?", "score>=?"], [uid(), st, min_score]
    if q:
        pattern = "%" + q.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%"
        where.append("(title LIKE ? ESCAPE '!' OR company LIKE ? ESCAPE '!' OR location LIKE ? ESCAPE '!')")
        params.extend((pattern, pattern, pattern))
    if source:
        where.append("source=?")
        params.append(source)
    where_sql = " AND ".join(where)
    order_sql = ("found_at DESC, score DESC, id DESC" if sort == "new"
                 else "score DESC, found_at DESC, id DESC")
    with db.conn() as c:
        total = c.execute(f"SELECT COUNT(*) FROM jobs WHERE {where_sql}", params).fetchone()[0]
        rows = [dict(r) for r in c.execute(
            f"SELECT * FROM jobs WHERE {where_sql} ORDER BY {order_sql} LIMIT ? OFFSET ?",
            params + [limit, offset])]
        applied = {(norm(r["title"]), norm(r["company"])) for r in c.execute(
            "SELECT title, company FROM jobs WHERE user_id=? AND status='applied' AND company<>''", (uid(),))}
    for j in rows:   # same title + company already applied to via another site
        j["dup_applied"] = bool(st != "applied" and j["company"] and (norm(j["title"]), norm(j["company"])) in applied)
    if paginated:
        return jsonify(jobs=rows, total=total, has_more=offset + len(rows) < total)
    return jsonify(rows)


@app.get("/api/counts")
@login_required
def counts():
    with db.conn() as c:
        return jsonify({r["status"]: r["n"] for r in c.execute(
            "SELECT status, COUNT(*) n FROM jobs WHERE user_id=? GROUP BY status", (uid(),))})


@app.post("/api/jobs/<int:jid>")
@login_required
def update(jid):
    new = (request.get_json(silent=True) or {}).get("status")
    if new not in ("new", "saved", "applied", "ignored"): return jsonify(ok=False), 400
    with db.conn() as c:
        c.execute(f"""UPDATE jobs SET status=?,
                      applied_at = CASE WHEN ?='applied' THEN COALESCE(applied_at, {db.now_sql()}) ELSE NULL END
                      WHERE id=? AND user_id=?""", (new, new, jid, uid()))
    return jsonify(ok=True)


@app.post("/api/clear")
@login_required
def clear():
    with db.conn() as c:
        c.execute("DELETE FROM jobs WHERE status='new' AND user_id=?", (uid(),))
    return jsonify(ok=True)


if __name__ == "__main__":
    threading.Timer(1.2, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    app.run(port=5000, debug=False)
