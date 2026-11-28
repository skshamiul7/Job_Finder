"""Turns a CV analysis into personal job-title recommendations, each with a reason.
Titles written in the CV come first; then typical roles of the person's field(s) that the CV gives evidence for."""
import re

import knowledge as K

LEVEL_WORDS = {"junior", "jr", "senior", "sr", "assistant", "associate", "trainee", "lead", "chief", "head", "staff", "deputy", "executive"}
STEP_UP_NOUNS = ("Executive", "Officer", "Engineer", "Developer", "Analyst", "Accountant", "Merchandiser", "Designer", "Teacher", "Nurse")


def _join(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


PRETTY = {"html": "HTML", "json": "JSON", "javascript": "JavaScript", "typescript": "TypeScript", "mysql": "MySQL", "postgresql": "PostgreSQL", "mongodb": "MongoDB",
          "github": "GitHub", "node.js": "Node.js", "next.js": "Next.js", "ms office": "MS Office", "wordpress": "WordPress",
          "scikit-learn": "scikit-learn", "powerpoint": "PowerPoint", "tensorflow": "TensorFlow", "pytorch": "PyTorch",
          "asp.net": "ASP.NET", ".net": ".NET", "ui/ux": "UI/UX", "ai": "AI", "nlp": "NLP", "erp": "ERP", "vat": "VAT",
          "ielts": "IELTS", "autocad": "AutoCAD", "solidworks": "SolidWorks", "quickbooks": "QuickBooks", "linkedin": "LinkedIn",
          "photoshop": "Photoshop", "ci/cd": "CI/CD", "rest api": "REST API", "api": "API", "tna": "TNA", "aql": "AQL", "bsci": "BSCI"}


ACRONYMS = {"sql", "css", "php", "seo", "erp", "crm", "sap", "cad", "pcr", "ehs", "qa", "qc", "hr", "it", "lc", "ui", "ux", "gmp", "hplc",
            "haccp", "ifrs", "cnc", "hvac", "plc", "scada", "hmi", "vfd", "etl", "aws", "gis", "bpo", "llb", "ngo", "rmg", "kpi", "pos"}


def pretty(s):
    s = s.strip()
    if s.lower() in PRETTY:
        return PRETTY[s.lower()]
    if s.lower() in ACRONYMS:
        return s.upper()
    return " ".join(w if w.isupper() else w.capitalize() for w in s.split())


def _title_case(t):
    keep = {"ui/ux": "UI/UX", "hr": "HR", "qa": "QA", "qc": "QC", "it": "IT", "seo": "SEO", ".net": ".NET", "ai/ml": "AI/ML", "php": "PHP"}
    return " ".join(keep.get(w.lower(), w if w[:1].isupper() else w.capitalize()) for w in t.split())


def recommend(a, limit=14):
    if not a or not (a["fields"] or a["titles"]):
        return []
    years, level = a["years"], a["level"]
    fresher = level == "fresher"
    low, edu = a.get("evidence_low") or a["whole_low"], a["education"]
    recs = {}

    def add(title, why, skills, field, source, score):
        key = re.sub(r"\s+", " ", title.lower()).strip()
        if key in recs and recs[key]["score"] >= score:
            return
        recs[key] = {"title": title, "why": why, "skills": [pretty(x) for x in skills[:5]], "field": field, "source": source, "score": round(score, 2)}

    role_index = {}
    for fid, f in K.FIELDS.items():
        for r in f["roles"]:
            role_index.setdefault(r["title"].lower(), (fid, r))

    # 1. job titles the CV or profile already states (any field, no fixed list)
    for t in a["titles"]:
        title = _title_case(t["title"])
        fid, role = role_index.get(title.lower(), (None, None))
        sk = [h for h in (role["hints"] if role else []) if h in low][:4]
        if t["source"] == "profile":
            add(title, "You named this as the job you want on your profile.", sk, K.FIELDS[fid]["name"] if fid else "", "profile", 12)
        else:
            add(title, "Your CV lists this role.", sk, K.FIELDS[fid]["name"] if fid else "", "cv", 11)
        words = title.split()
        if words[0].lower() in LEVEL_WORDS and len(words) > 2:                 # "Junior Accountant" -> also "Accountant"
            base = " ".join(words[1:])
            add(base, f"The same role without the level, from \"{title}\" in your CV.", sk, "", "cv", 7)
        elif 3 <= years < 12 and words[-1] in STEP_UP_NOUNS and words[0].lower() not in LEVEL_WORDS:
            add("Senior " + title, f"A step up from {title} with about {years:g} years of experience.", sk, "", "cv", 6.5)

    # 2. typical roles of the person's field(s), only where the CV gives evidence
    if a["fields"]:
        top = a["fields"][0][1]
        for fid, fscore in a["fields"]:
            w = fscore / top
            fname = K.FIELDS[fid]["name"]
            for r in K.FIELDS[fid]["roles"]:
                ev = [h for h in r["hints"] if re.search(r"(?<![a-z0-9])" + re.escape(h) + r"(?![a-z0-9])", low)]
                lvl = r["level"]
                if lvl == "senior" and years < 5:
                    continue
                if lvl == "entry" and years >= 5 and len(ev) < 2:
                    continue
                if w < 0.6 and len(ev) < 2 and not (fresher and lvl == "entry" and ev):
                    continue
                if not ev and not (w >= 0.9 and lvl in ("entry", "any") and (fresher or years < 3)):
                    continue
                sc = 2.0 * w + 0.7 * min(len(ev), 3)
                if ev and r["hints"][0] in ev:
                    sc += 1.2                      # the role's signature skill is in the CV (python for Python Developer)
                if lvl == "entry":
                    sc += 1.0 if fresher else (-0.7 if years >= 3 else 0)
                elif lvl == "senior":
                    sc += 0.8
                elif fresher:
                    sc += 0.2
                parts = []
                if fid in edu["fields"] and edu["field"]:
                    parts.append(f"Your degree in {edu['field']} fits this field.")
                if ev:
                    parts.append(f"Your CV mentions {_join(pretty(e) for e in ev[:3])}.")
                if lvl == "entry" and fresher:
                    parts.append("A common starting role for recent graduates.")
                elif lvl == "senior":
                    parts.append(f"Fits your {years:g} years of experience.")
                if not parts:
                    parts.append(f"Fits the {fname} field shown in your CV.")
                add(r["title"], " ".join(parts), ev, fname, "field", sc)

    ranked = sorted(recs.values(), key=lambda x: -x["score"])
    out = ranked[:limit]
    for fid, _ in a["fields"][1:]:                      # every field of the CV gets a place, e.g. Data & AI for a CSE graduate
        fname = K.FIELDS[fid]["name"]
        if sum(1 for r in out if r["field"] == fname) < 2:
            out += [r for r in ranked if r["field"] == fname and r not in out][:2 - sum(1 for r in out if r["field"] == fname)]
    return out


def summary(a):
    """A short description of what was understood from the CV, shown above the recommendations."""
    if not a or not a["has_text"]:
        return {}
    e = a["education"]
    degree = " in ".join(x for x in (e["level"], e["field"]) if x) if (e["level"] or e["field"]) else ""
    return {"education": degree, "level": a["level"], "years": a["years"],
            "fields": [K.FIELDS[f]["name"] for f, _ in a["fields"]], "skills": len(a["skills"])}


def search_skills(q, mine=(), limit=8):
    """Type-ahead for the skills box: the user's own CV skills first, then skills known across all fields."""
    import cv_analyzer
    q = (q or "").strip().lower()
    if not q:
        return []
    out, seen = [], set()
    for pool, own in ((mine, True), (cv_analyzer.VOCAB, False)):
        for s in pool:
            sl = s.lower()
            if sl in seen or not (sl.startswith(q) or any(w.startswith(q) for w in re.split(r"[\s/\-]+", sl)) or q in sl):
                continue
            seen.add(sl); out.append({"title": pretty(s), "cv": own})
    out.sort(key=lambda x: (not x["cv"], not x["title"].lower().startswith(q)))
    return out[:limit]


def search_titles(q, limit=8):
    """Type-ahead for the job title box. Matches the built-in catalogue; anything else the user types is still allowed."""
    q = (q or "").strip().lower()
    if not q:
        return []
    first, rest = [], []
    for title, fname in K.all_titles():
        tl = title.lower()
        if tl.startswith(q) or any(w.startswith(q) for w in re.split(r"[\s/()\-]+", tl)):
            first.append({"title": title, "field": fname})
        elif q in tl:
            rest.append({"title": title, "field": fname})
    return (first + rest)[:limit]
