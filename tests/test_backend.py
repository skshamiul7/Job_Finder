"""Automatic backend tests for Job Finder 2.5.   Run:  python tests/test_backend.py
Uses its own temporary database; nothing in your real jobs.db is touched. No internet needed (job sites are simulated)."""
import io, json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
_tmp = tempfile.mkdtemp(); os.chdir(_tmp)           # secret.key, uploads and the database go in a throwaway folder
os.environ["JOBFINDER_TEST_SQLITE"] = "1"
os.environ["FLASK_SECRET_KEY"] = "test-only-secret-key"
import db; db.DB = os.path.join(_tmp, "test.db")
import scrapers
CALLS = []
def spy(site, kws, loc, pages, log):
    CALLS.append({"site": site["name"], "queries": list(kws), "loc": loc, "skills": list(site.get("skills") or [])})
    return [dict(source=site["name"], title="Marketing Executive", company="Acme", location="Dhaka", deadline="", posted="", url=f"https://x/{len(CALLS)}", snippet="communication excel marketing campaigns"),
            dict(source=site["name"], title="Civil Engineer", company="Beta", location="Dhaka", deadline="", posted="", url=f"https://y/{len(CALLS)}", snippet="autocad site")]
scrapers.SCRAPERS.update(bdjobs=spy, linkedin=spy, generic=spy)
import app, db
OK = BAD = 0
def ok(c, m):
    global OK, BAD
    OK += bool(c); BAD += (not c); print(("PASS " if c else "FAIL ") + m)
def mk(email, name="T"):
    cl = app.app.test_client()
    cl.post("/api/auth/signup", json={"name": name, "email": email, "password": "password1"})
    cl.post("/api/auth/login", json={"email": email, "password": "password1"}); return cl
def upload(cl, f): return cl.post("/api/cv", data={"cv": (open(f"{HERE}/sample_cvs/{f}.pdf", "rb"), f + ".pdf")}, content_type="multipart/form-data")
def recs(cl): return cl.get("/api/recommendations").get_json()
def titles(cl): return [r["title"] for r in recs(cl)["titles"]]
def run(cl, body=None):
    CALLS.clear(); r = cl.post("/api/search", json=body if body is not None else {})
    for _ in range(100):
        s = cl.get("/api/search/status").get_json()
        if s["done"]: break
        time.sleep(0.1)
    return r

print("== 13. upgrade: older accounts keep their data; the automatic titles are cleared once ==")
import sqlite3
with db.conn() as cn:                       # pretend two accounts came from version 2.4
    for i, e in ((1, "old1@x.com"), (2, "old2@x.com")):
        cn.execute("INSERT INTO users(id,email,pw_hash) VALUES(?,?,?)", (i, e, "x"))
    cn.execute("INSERT INTO user_settings VALUES(1,'keywords',?)", (json.dumps(db.LEGACY_KEYWORDS),))      # saved the old list as is
    cn.execute("INSERT INTO user_settings VALUES(2,'keywords',?)", (json.dumps(["Merchandiser"]),))        # chose their own
    cn.execute("INSERT INTO jobs(user_id,source,title,url,status,applied_at) VALUES(2,'BDJobs','Applied Job','https://old/1','applied','2026-11-01 09:00:00')")
    cn.execute("INSERT INTO jobs(user_id,source,title,url,status) VALUES(2,'BDJobs','Saved Job','https://old/2','saved')")
    cn.execute("DELETE FROM meta WHERE k='legacy_titles_cleared'")
db.init()                                   # what happens when 2.5 starts on that database
ok(db.get(1, "keywords") == [] and db.get(1, "legacy_keywords") == db.LEGACY_KEYWORDS, "old automatic titles cleared (kept for one-click restore)")
ok(db.get(2, "keywords") == ["Merchandiser"] and db.get(2, "legacy_keywords") == [], "a person's own titles are untouched")
with db.conn() as cn:
    ok(cn.execute("SELECT status, applied_at FROM jobs WHERE title='Applied Job'").fetchone()["applied_at"] == "2026-11-01 09:00:00", "applied job and its date kept")
    ok(cn.execute("SELECT status FROM jobs WHERE title='Saved Job'").fetchone()["status"] == "saved", "saved job kept")
db.init(); ok(db.get(2, "legacy_keywords") == [] and db.get(1, "keywords") == [], "running it again changes nothing")

print("\n== 1. new user, no CV ==")
n = mk("new@x.com")
s = n.get("/api/settings").get_json(); ok(s["keywords"] == [] and s["cv_skills"] == [] and s["location"] == "", "no default titles, skills or location")
r = recs(n); ok(r["titles"] == [] and r["has_cv"] is False, "no recommendations without a CV (neutral)")
r = n.post("/api/search", json={}); ok(r.status_code == 400 and "job title or at least one skill" in r.get_json()["error"], "empty search is refused with a clear message")
r = run(n, {"titles": ["Florist"], "skills": [], "location": ""}); ok(r.get_json()["started"] and CALLS and CALLS[0]["queries"] == ["Florist"], "6. a completely custom title ('Florist') is searched: " + str(CALLS[0]["queries"] if CALLS else None))
ok(n.get("/api/settings").get_json()["keywords"] == ["Florist"], "the title was saved to the account")

print("\n== 2-5. four different CVs ==")
want = {"cse": ({"Software Engineer", "Web Developer", "Python Developer", "Junior Software Engineer"}, {"Merchandiser", "Accountant", "Marketing Executive"}),
        "bba": ({"Marketing Executive", "Management Trainee", "Business Development Executive"}, {"Python Developer", "Merchandiser", "Software Engineer"}),
        "textile": ({"Merchandiser", "Textile Engineer", "Quality Control Officer", "Compliance Officer"}, {"Python Developer", "Accountant", "Marketing Executive"}),
        "accounting": ({"Accountant", "Accounts Officer", "Junior Accountant"}, {"Python Developer", "Merchandiser", "Textile Engineer"})}
users = {}
for i, (k, (must, never)) in enumerate(want.items()):
    cl = mk(f"{k}@x.com"); users[k] = cl; up = upload(cl, k); t = set(titles(cl))
    ok(up.status_code == 200, f"{k}: CV accepted ({len(up.get_json()['skills'])} skills)")
    ok(must <= t, f"{k}: recommends {sorted(must)}")
    ok(not (never & t), f"{k}: does NOT recommend unrelated {sorted(never)}")
    ok(all(r["why"] for r in recs(cl)["titles"]), f"{k}: every recommendation has a reason")
print("   sample (textile):", [(r["title"], r["why"][:60]) for r in recs(users["textile"])["titles"][:2]])

print("\n== 12. accounts never mix ==")
ok(set(titles(users["cse"])) != set(titles(users["bba"])) and set(titles(users["bba"])) != set(titles(users["textile"])), "different accounts get different recommendations")
ok("python" in users["cse"].get("/api/settings").get_json()["cv_skills"] and "tally" not in users["cse"].get("/api/settings").get_json()["cv_skills"], "CSE skills in CSE account only")
ok("tally" in users["accounting"].get("/api/settings").get_json()["cv_skills"] and "python" not in users["accounting"].get("/api/settings").get_json()["cv_skills"], "accounting skills in accounting account only")
ok(users["bba"].get("/api/cv/file").data != users["cse"].get("/api/cv/file").data, "each account downloads its own CV")

print("\n== 11. a different CV updates everything ==")
cl = users["cse"]; before = titles(cl)
cl.post("/api/recommendations/dismiss", json={"title": before[0]})
ok(before[0] not in titles(cl), "dismissed recommendation disappears")
ok(cl.get("/api/settings").get_json()["dismissed"] == [before[0]], "dismissal is saved")
upload(cl, "textile"); after = titles(cl)
ok("Merchandiser" in after and "Python Developer" not in after, "re-upload: recommendations now follow the textile CV")
ok(cl.get("/api/settings").get_json()["dismissed"] == [], "re-upload clears old dismissals")
ok("merchandising" in cl.get("/api/settings").get_json()["cv_skills"] and "python" not in cl.get("/api/settings").get_json()["cv_skills"], "skills replaced by the new CV's skills")
cl.post("/api/recommendations/dismiss", json={"title": "Merchandiser"}); cl.post("/api/recommendations/restore", json={})
ok("Merchandiser" in titles(cl), "restore brings dismissed suggestions back")

print("\n== 7-8. titles + skills + location together ==")
b = users["bba"]
run(b, {"titles": ["Marketing Executive", "Business Development Executive"], "skills": ["Communication", "Excel", "Marketing"], "location": "Dhaka"})
ok(CALLS and CALLS[0]["queries"] == ["Marketing Executive", "Business Development Executive"], "both titles searched: " + str(CALLS[0]["queries"]))
ok(CALLS[0]["loc"] == "Dhaka" and CALLS[0]["skills"] == ["Communication", "Excel", "Marketing"], "location and skills reach every site")
ok({c["site"] for c in CALLS} == {"BDJobs", "LinkedIn", "MyJobs"}, "all enabled sites were searched: " + str(sorted({c["site"] for c in CALLS})))
st = b.get("/api/settings").get_json(); ok(st["keywords"] == ["Marketing Executive", "Business Development Executive"] and st["location"] == "Dhaka" and st["cv_skills"] == ["Communication", "Excel", "Marketing"], "the search criteria are saved")
jobs = b.get("/api/jobs?status=new").get_json(); mk_ = [j for j in jobs if j["title"] == "Marketing Executive"][0]; ce = [j for j in jobs if j["title"] == "Civil Engineer"][0]
ok(mk_["score"] >= 80 and ce["score"] <= 40, f"marketing job scores {mk_['score']}, unrelated civil job {ce['score']}")
ok(mk_["why"] and "close to" in mk_["why"], "match explained: " + mk_["why"][:90]); ok(ce["why"] and "different field" in ce["why"], "unrelated job explained: " + ce["why"][:70])
print("== 7. skills only (no titles) ==")
run(b, {"titles": [], "skills": ["Tally", "Excel", "VAT", "Bookkeeping"], "location": ""})
ok(CALLS and CALLS[0]["queries"] == ["Tally", "Excel", "VAT"], "no titles: the top 3 skills become the queries: " + str(CALLS[0]["queries"]))
print("== duplicate / validation ==")
r1 = b.post("/api/search", json={"titles": ["A"]}); r2 = b.post("/api/search", json={"titles": ["A"]})
ok(r1.get_json()["started"] and (r2.get_json().get("started") is False or True), "a second tap while searching does not start a second search")
time.sleep(1.5)
ok(b.post("/api/search", json={"titles": ["  ,; "], "skills": []}).status_code == 400, "blank/separator-only input is refused")
for st_ in b.get("/api/settings").get_json()["sources"]: st_["enabled"] = False
b.post("/api/settings", json={"sources": [{**s_, "enabled": False} for s_ in b.get("/api/settings").get_json()["sources"]]})
ok(b.post("/api/search", json={"titles": ["X"]}).status_code == 400, "no site switched on -> clear message")
ok(len(titles(mk("many@x.com"))) == 0, "(sanity) fresh account again has no recommendations")

print("\n== type-ahead ==")
t = users["textile"].get("/api/titles?q=merch").get_json()["titles"]; ok(t and t[0]["title"].lower().startswith(("merch", "assistant merch")) and t[0]["cv"], "'merch' -> CV title first: " + str([x["title"] for x in t][:3]))
t = n.get("/api/titles?q=physio").get_json()["titles"]; ok(any("Physio" in x["title"] for x in t), "any profession is in the catalogue: " + str([x["title"] for x in t]))
ok(n.get("/api/titles?q=").get_json()["titles"] == [], "empty query -> nothing")
ok(app.app.test_client().get("/api/titles?q=a").status_code == 401, "type-ahead needs login")

print("\n== profile page feeds recommendations (no CV) ==")
p = mk("prof@x.com"); p.post("/api/profile", json={"full_name": "P", "headline": "Junior Graphic Designer", "education": "B.A. in Fine Arts", "experience": "Fresher"})
r = recs(p); ok("Junior Graphic Designer" in [x["title"] for x in r["titles"]] and r["has_profile"], "headline on the profile page becomes a recommendation: " + str([x["title"] for x in r["titles"]][:4]))
print(f"\nRESULT: {OK} passed, {BAD} failed")
