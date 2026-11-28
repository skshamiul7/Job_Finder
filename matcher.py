"""Scores a job against what the user is looking for, and says why.

Five things are compared (weights in WEIGHTS):
  title   how close the job title is to a title the user searches (works for any profession, no fixed title list)
  skills  how many of the user's skills appear in the job text
  field   is the job in the same professional field as the user's CV / search
  level   does the seniority suit the user (fresher vs senior)
  place   does the location match
A part that cannot be checked (a job with no description, no location given...) is left out and the rest is rescaled,
so a missing description never counts against a job. Unrelated jobs cannot score high on a stray keyword.
"""
import re
from dataclasses import dataclass, field as dfield

import knowledge as K
from cv_analyzer import has

WEIGHTS = {"title": 45, "skills": 25, "field": 15, "level": 10, "place": 5}

# ------------------------------------------------------------------ title understanding
STOP = {"and", "of", "the", "for", "in", "at", "a", "an", "to", "with", "ltd", "limited", "plc", "pvt", "co", "company", "inc", "bd", "dept",
        "department", "section", "unit", "vacancy", "vacancies", "required", "wanted", "urgent", "hiring", "job", "jobs", "position", "post", "male", "female"}
LEVEL_J = {"junior", "jr", "trainee", "associate", "assistant", "asst", "entry", "fresher", "freshers", "graduate", "intern", "internship", "apprentice", "probationary"}
LEVEL_S = {"senior", "sr", "lead", "principal", "chief", "head", "director", "deputy", "gm", "agm", "dgm", "avp", "vp", "executive-director"}
ROLE_EXACT = {}
for canon, words_ in {"dev": "engineer engineers developer developers programmer programmers coder engineering",
                      "exec": "executive executives officer officers specialist specialists representative representatives",
                      "mgr": "manager managers", "analyst": "analyst analysts", "designer": "designer designers",
                      "teach": "teacher teachers lecturer lecturers instructor tutor professor", "consult": "consultant consultants advisor adviser",
                      "tech": "technician technologist", "coord": "coordinator coordinators supervisor"}.items():
    for w in words_.split():
        ROLE_EXACT[w] = canon
PHRASES = [(r"human resources?", "hr"), (r"information technology", "it"), (r"quality (assurance|control)", "quality"), (r"\b(qa|qc)\b", "quality"),
           (r"front[- ]end", "frontend"), (r"back[- ]end", "backend"), (r"full[- ]?stack", "fullstack"), (r"ui\s*/\s*ux", "ui ux"),
           (r"customer (service|support|care)", "customer service"), (r"c\s*&\s*f", "cnf"), (r"\bsupport\b", "service"), (r"\bcare\b", "service")]
ALIAS = {"accounts": "account", "accounting": "account", "accountant": "account", "accountants": "account", "marketing": "market",
         "marketer": "market", "merchandiser": "merchandis", "merchandising": "merchandis", "merchandisers": "merchandis",
         "recruitment": "recruit", "recruiter": "recruit", "banking": "bank", "banker": "bank", "auditor": "audit", "auditing": "audit",
         "teaching": "teach", "nurse": "nursing", "nurses": "nursing", "sales": "sale", "programming": "program", "designing": "design",
         "textiles": "textile", "garment": "garments", "apparel": "garments", "logistic": "logistics", "procurement": "purchas",
         "purchasing": "purchas", "purchase": "purchas", "writing": "write", "writer": "write", "photographer": "photograph",
         "photography": "photograph", "pharmacist": "pharmacy", "pharmaceutical": "pharmacy", "hr": "hr", "it": "it"}
SUFFIXES = ("ations", "ation", "ments", "ment", "ings", "ing", "ers", "ors", "ists", "ist", "ies", "es", "s", "er", "or", "al", "ic")


def stem(w):
    if w in ALIAS:
        return ALIAS[w]
    for suf in SUFFIXES:
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)]
    return w


@dataclass
class Parsed:
    dom: list = dfield(default_factory=list)       # field words (software, marketing, textile...)
    roles: set = dfield(default_factory=set)       # kind of role (developer/engineer, executive/officer, manager...)
    junior: bool = False
    senior: bool = False


def parse_title(t):
    s = (t or "").lower().replace("&", " and ")
    for rx, rep in PHRASES:
        s = re.sub(rx, rep, s)
    p = Parsed()
    for w in re.findall(r"[a-z0-9+#.]+", s):
        w = w.strip(".")
        if not w or w in STOP:
            continue
        if w in LEVEL_J:
            p.junior = True
        elif w in LEVEL_S:
            p.senior = True
        elif w in ROLE_EXACT:
            p.roles.add(ROLE_EXACT[w])
            if ROLE_EXACT[w] == "mgr":
                p.senior = p.senior or "assistant" not in s
        elif len(w) > 1 or w == "c":
            p.dom.append(stem(w))
    return p


def _same(a, b):
    return a == b or (len(a) >= 4 and len(b) >= 4 and (a.startswith(b) or b.startswith(a)))


def title_similarity(job_title, query):
    """0..1. 'Junior Software Engineer' vs 'Associate Software Developer' is close to 1; vs 'Civil Engineer' it is tiny."""
    j, q = parse_title(job_title), parse_title(query)
    qd, jd = set(q.dom), set(j.dom)
    if not qd and not q.roles:
        return 0.0
    if q.roles and j.roles:
        role = 1.0 if q.roles & j.roles else 0.25
    elif q.roles and not j.roles:
        role = 0.5
    else:
        role = None
    if not qd:                                        # a query like "Manager": only the kind of role can be compared
        return 0.7 * (role or 0)
    shared = [x for x in qd if any(_same(x, y) for y in jd)]
    if not shared:
        return 0.1 * (role if role is not None else 0.5)
    cov = len(shared) / len(qd)
    matched = [y for y in jd if any(_same(x, y) for x in qd)]
    prec = len(matched) / len(jd) if jd else 1.0
    return min(1.0, 0.5 * cov + 0.2 * prec + 0.3 * (role if role is not None else 0.8))


# ------------------------------------------------------------------ fields of a job text
def job_fields(title, snippet=""):
    """{field id: score} from the words of a job title and description."""
    tl, sl = (title or "").lower(), (snippet or "").lower()
    plain = re.sub(r"\s*\(.*?\)", "", tl).strip()
    out = {}
    for fid, f in K.FIELDS.items():
        s = 3 * len([k for k in f["keywords"] if has(tl, k)]) + min(len([k for k in f["keywords"] if has(sl, k)]), 4)
        s += 6 if any(r["title"].lower() == plain for r in f["roles"]) else 0
        s += 2 * len([sk for sk in f["skills"] if len(sk) > 3 and has(tl, sk)])
        if s:
            out[fid] = s
    return out


def fields_of_search(titles, skills):
    """Fields implied by the titles and skills a user types (used when there is no CV)."""
    w = {}
    for t in titles:
        jf = job_fields(t)
        if jf:
            best = max(jf, key=jf.get)
            w[best] = w.get(best, 0) + 2.0
    for s in skills:
        for fid, f in K.FIELDS.items():
            if s.lower() in f["skills"]:
                w[fid] = w.get(fid, 0) + 0.5
    return w


# ------------------------------------------------------------------ the user's side
@dataclass
class Profile:
    titles: list = dfield(default_factory=list)
    skills: list = dfield(default_factory=list)
    location: str = ""
    fields: dict = dfield(default_factory=dict)    # field id -> weight (1.0 = main field)
    level: str = ""                                # fresher / junior / mid / senior / ""
    has_cv: bool = False


def build_profile(titles, skills, location, analysis=None):
    titles = [t for t in titles if t]
    skills = [s.lower() for s in skills if s]
    fields, level = {}, ""
    if analysis and analysis.get("fields"):
        top = analysis["fields"][0][1] or 1
        fields = {fid: sc / top for fid, sc in analysis["fields"]}
    if analysis and analysis.get("has_text"):
        level = analysis["level"]
    for fid, w in fields_of_search(titles, skills).items():     # what the user types also counts
        fields[fid] = max(fields.get(fid, 0), min(1.0, w / 2.0) * (0.8 if analysis else 1.0))
    if not level and titles:
        ps = [parse_title(t) for t in titles]
        if any(p.junior for p in ps) and not any(p.senior for p in ps):
            level = "fresher"
        elif any(p.senior for p in ps) and not any(p.junior for p in ps):
            level = "senior"
    return Profile(titles, skills, (location or "").strip(), fields, level, bool(analysis and analysis.get("has_text")))


# ------------------------------------------------------------------ scoring
LEVEL_FIT = {  # user level -> fit for (junior job, neutral job, senior job)
    "fresher": (1.0, 0.7, 0.15), "junior": (1.0, 0.8, 0.3), "mid": (0.5, 1.0, 0.75), "senior": (0.2, 0.8, 1.0)}


def _list(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def score_job(job, p):
    """-> (score 0..100, explanation string)"""
    title, snippet, loc = job.get("title", ""), job.get("snippet", "") or "", job.get("location", "") or ""
    text = (title + " " + snippet).lower()
    parts, reasons, warns = {}, [], []

    best, bq = 0.0, ""                                                  # title
    if p.titles:
        for q in p.titles:
            sim = title_similarity(title, q)
            if sim > best:
                best, bq = sim, q
        parts["title"] = best
        if best >= 0.8:
            reasons.append(f'Title very close to "{bq}"')
        elif best >= 0.5:
            reasons.append(f'Title similar to "{bq}"')
        elif best >= 0.25:
            reasons.append(f'Title related to "{bq}"')

    matched = [s for s in p.skills if has(text, s)]                     # skills
    if p.skills and (len(snippet) >= 40 or matched):
        parts["skills"] = min(1.0, len(matched) / max(2, min(len(p.skills), 4)))
        if matched:
            reasons.append(f"Skills match: {_list(matched[:4])}")
    unverified = bool(p.skills) and "skills" not in parts

    jf = job_fields(title, snippet)                                     # field
    jtop = max(jf, key=jf.get) if jf and max(jf.values()) >= 3 else None
    if p.fields and jtop:
        user_top = max(p.fields.values())
        parts["field"] = (p.fields.get(jtop, 0) / user_top) if jtop in p.fields else 0.0
        if parts["field"] >= 0.5:
            reasons.append(f"Same field: {K.FIELDS[jtop]['name']}")
        elif parts["field"] == 0:
            warns.append(f"Looks like a different field: {K.FIELDS[jtop]['name']}")

    jp = parse_title(title)                                             # seniority
    jlevel = 0 if jp.junior else 2 if jp.senior else 1
    if p.level in LEVEL_FIT:
        parts["level"] = LEVEL_FIT[p.level][jlevel]
        if parts["level"] >= 0.9 and jlevel == 0:
            reasons.append("Entry-level role")
        elif parts["level"] <= 0.2:
            warns.append("Senior role, may need more experience")

    if p.location and loc:                                              # place
        tokens = [t.strip().lower() for t in re.split(r"[,/]", p.location) if t.strip() and t.strip().lower() != "bangladesh"]
        if tokens:
            low = loc.lower()
            if any(t in low for t in tokens):
                parts["place"] = 1.0
                reasons.append(f"In {loc.split(',')[0].strip()}")
            elif low.strip() in ("bangladesh", "anywhere in bangladesh") or "remote" in low:
                parts["place"] = 0.5
            else:
                parts["place"] = 0.0
                warns.append(f"In {loc.split(',')[0].strip()}, not {p.location}")

    if not parts:
        return 0, ""
    score = 100 * sum(WEIGHTS[k] * v for k, v in parts.items()) / sum(WEIGHTS[k] for k in parts)

    if p.titles and best < 0.25 and len(matched) < 2:                   # a stray keyword must not make an unrelated job look good
        score = min(score, 38)
        if not reasons:
            warns.insert(0, "No clear link to your search")
    elif not p.titles and len(matched) < 2:
        score = min(score, 45)
    if parts.get("level", 1) <= 0.2:                                   # a senior post for a fresher: clearly lower
        score *= 0.72
    if unverified:
        score *= 0.93                                                 # skills could not be checked: only the title was available
    score = int(round(max(0, min(100, score))))
    ordered = (warns + reasons) if score < 40 else (reasons[:3] + warns)   # a weak match leads with the reason it is weak
    return score, "; ".join(ordered[:4])


# ------------------------------------------------------------------ older helpers (kept so other code keeps working)
GENERIC = {"junior", "senior", "associate", "executive", "manager", "officer", "assistant", "intern", "trainee", "fresher", "entry", "level",
           "and", "the", "for"}


def words(k):
    return [w for w in re.findall(r"[a-z0-9+#.]+", k.lower()) if len(w) > 2 and w not in GENERIC]


def score(job, keywords, skills, location=""):
    return score_job(job, build_profile(list(keywords), list(skills), location))[0]
