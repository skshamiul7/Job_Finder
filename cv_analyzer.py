"""Reads a CV (plain text) and works out: education, experience level, skills, job titles already held,
and which professional fields the person belongs to. Works for any field, not only IT.
No network and no paid service is used."""
import re
from datetime import date
from functools import lru_cache

import knowledge as K


# ------------------------------------------------------------------ small helpers
@lru_cache(maxsize=None)
def _term_re(term):
    return re.compile(r"(?<![a-z0-9])" + re.escape(term.lower()) + r"(?![a-z0-9])")


def has(text, term):
    return bool(_term_re(term).search(text))


def hits(text, terms):
    return [t for t in terms if has(text, t)]


# ------------------------------------------------------------------ sections
HEADINGS = {
    "education": r"education(al)?( qualifications?| background| details)?|academic (qualifications?|background|record|profile|history)|qualifications?",
    "experience": r"(work |professional |employment |job |career |internship )?(experience|history)|employment( history)?|internships?|work experience (&|and) internships?",
    "skills": r"(technical |key |core |professional |computer |it |soft |software |relevant )?(skills?|competenc(y|ies))( (&|and) (abilities|tools))?|expertise|academic expertise|areas? of expertise|technical proficiency|proficiency|tools( (&|and) technologies)?",
    "projects": r"(academic |personal |key |final year |major )?projects?|thesis|research( work| projects?)?",
    "certs": r"certifications?|certificates?|trainings?|courses?|workshops?|professional development|(training|courses) (&|and) certifications?|licen[cs]es?",
    "summary": r"(career |professional )?(objective|summary)|profile|about me|personal statement|career profile",
    "other": r"languages?( skills?)?|references?|personal (information|details|profile)|interests?|hobbies|declaration|achievements?|awards?( (&|and) honou?rs)?|extra[- ]?curricular( activities)?|self[- ]?commitment|activities|volunteer(ing)?( experience)?",
}
_HEAD_RE = {k: re.compile(v, re.I) for k, v in HEADINGS.items()}
_BULLET = r"[\s•\-\*▪●○➢>·◦■□✓➤–—]+"


def _heading_of(line):
    """(section, rest_of_line) if this line starts a section, else (None, line)."""
    s = re.sub(r"^" + _BULLET, "", line).strip()
    if not s or len(s) > 90:
        return None, line
    m = re.match(r"^([A-Za-z&/ ]{3,45}?)\s*[:\-–—]\s*(.*)$", s)
    head, rest = (m.group(1).strip(), m.group(2)) if m else (s.rstrip(":").strip(), "")
    if len(head) > 45:
        return None, line
    for name, rx in _HEAD_RE.items():
        if rx.fullmatch(head):
            return name, rest
    return None, line


def split_sections(text):
    secs, cur = {"top": []}, "top"
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        name, rest = _heading_of(line)
        if name:
            cur = name
            secs.setdefault(cur, [])
            if rest.strip():
                secs[cur].append(rest.strip())
        else:
            secs.setdefault(cur, []).append(line)
    return {k: "\n".join(v) for k, v in secs.items()}


# ------------------------------------------------------------------ education
LEVEL_PATTERNS = [
    ("PhD", r"\bph\.?\s?d\b|\bdoctorate\b|\bm\.?\s?phil\b"),
    ("Master", r"\bmaster'?s?\b|\bm\.?\s?sc\b|\bmsc\b|\bmba\b|\bm\.?\s?com\b|\bm\.?\s?s\.?\s?s\b|\bllm\b|\bm\.?\s?pharm\b|\bm\.?\s?a\b(?=[\s.(,:-])|\bm\.?\s?ed\b"),
    ("Bachelor", r"\bbachelor'?s?\b|\bb\.?\s?sc\b|\bbsc\b|\bbba\b|\bb\.?\s?com\b|\bb\.?\s?s\.?\s?s\b|\bb\.?\s?pharm\b|\bb\.?\s?ed\b|\bb\.?\s?tech\b|\bmbbs\b|\bbds\b|\bllb\b|\bhonou?rs\b|\bb\.?\s?a\b(?=[\s.(,:-])|\bb\.?\s?eng\b"),
    ("Diploma", r"\bdiploma\b"),
    ("HSC", r"\bhsc\b|higher secondary|\ba[- ]level\b|\bdakhil\b|\balim\b"),
    ("SSC", r"\bssc\b|secondary school certificate|\bo[- ]level\b"),
]
_ORDER = ["SSC", "HSC", "Diploma", "Bachelor", "Master", "PhD"]
_DEG_WORD = re.compile(r"(bachelor'?s?|master'?s?|b\.?\s?sc\.?|m\.?\s?sc\.?|bba|mba|b\.?\s?com\.?|m\.?\s?com\.?|diploma|llb|mbbs|b\.?\s?pharm|b\.?\s?ed|b\.?\s?a\.?|m\.?\s?a\.?|b\.?\s?s\.?\s?s|m\.?\s?s\.?\s?s|b\.?\s?tech|honou?rs)", re.I)


def find_education(sections, whole):
    edu = sections.get("education", "")
    if not edu:                                  # no heading: use lines that look like education
        edu = "\n".join(l for l in whole.splitlines() if re.search(r"universit|college|institut|cgpa|gpa|passing year|graduat|bachelor|master|diploma", l, re.I))
    low = edu.lower()
    level = None
    for name, rx in LEVEL_PATTERNS:
        if re.search(rx, low):
            if level is None or _ORDER.index(name) > _ORDER.index(level):
                level = name
    field = ""
    best_rank = -1
    for line in edu.splitlines():                # the line with the highest degree gives the subject
        for name, rx in LEVEL_PATTERNS:
            if name in ("SSC", "HSC") or not re.search(rx, line.lower()):
                continue
            rank = _ORDER.index(name)
            if rank <= best_rank:
                continue
            paren = re.search(r"\(([^)]{4,70})\)", line)            # B.Sc. (Computer Science & Engineering)
            sub = re.search(r"\b(?:of|in|on)\s+([A-Za-z&,/\- ]{3,70})", line)    # B.Sc. in Textile Engineering (Wet Process)
            generic = {"science", "arts", "commerce", "engineering", "business", "social science", "social sciences"}
            if sub and re.split(r"\(", sub.group(1))[0].strip().lower() not in generic:
                cand = sub.group(1)
            elif paren:
                cand = paren.group(1)
            else:
                cand = sub.group(1) if sub else _DEG_WORD.sub("", line)
            cand = re.split(r"\b(?:passing|result|cgpa|gpa|institute|university|board|year)\b|[,:\n|]", cand, 1, flags=re.I)[0]
            cand = re.sub(r"[^A-Za-z&/ \-]", " ", cand).strip(" -/&")
            cand = re.sub(r"\s+", " ", cand)
            if len(cand) >= 3:
                field, best_rank = cand, rank
    fields = []
    for fid, f in K.FIELDS.items():
        if hits(low, f["degrees"]) or (field and hits(field.lower(), f["degrees"])):
            fields.append(fid)
    return {"level": level or "", "field": field, "fields": fields, "text": edu}


# ------------------------------------------------------------------ experience
ROLE_NOUNS = ("Executive|Officer|Engineer|Manager|Developer|Analyst|Assistant|Intern|Trainee|Merchandiser|Accountant|Teacher|Lecturer|"
              "Designer|Specialist|Coordinator|Supervisor|Consultant|Administrator|Technician|Nurse|Doctor|Pharmacist|Writer|Editor|"
              "Researcher|Associate|Programmer|Architect|Director|Representative|Operator|Auditor|Advisor|Planner|Inspector|Surveyor|"
              "Technologist|Scientist|Instructor|Tutor|Receptionist|Secretary|Clerk|Cashier|Journalist|Photographer|Illustrator|"
              "Copywriter|Strategist|Recruiter|Chemist|Lawyer|Advocate|Counsel|Head|Lead|Expert|Professor|Agent|Fellow")
_CAP = r"[A-Z][A-Za-z0-9&/+.\-]*"
TITLE_RE = re.compile(rf"\b((?:{_CAP}\s+(?:(?:&|of|and|in)\s+)?){{0,3}}(?:{ROLE_NOUNS}))\b")
LEAD_WORDS = {"worked", "as", "the", "a", "an", "and", "at", "for", "of", "in", "with", "my", "role", "position", "title", "current", "present",
              "previous", "senior"}   # 'senior' handled below
_MONTHS = "jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec"
RANGE_RE = re.compile(rf"(?:(?P<m1>{_MONTHS})[a-z]*\.?,?\s+)?(?P<y1>(?:19|20)\d\d)\s*(?:-|–|—|to|until|till)\s*(?:(?P<m2>{_MONTHS})[a-z]*\.?,?\s+)?(?P<y2>(?:19|20)\d\d|present|current|ongoing|now|date)\b", re.I)


def _mnum(m):
    return (_MONTHS.split("|").index(m.lower()[:3]) + 1) if m else None


def estimate_years(sections, whole, today=None):
    today = today or date.today()
    exp = sections.get("experience", "")
    months = 0
    for m in RANGE_RE.finditer(exp):
        y1 = int(m.group("y1")); m1 = _mnum(m.group("m1")) or 1
        end = m.group("y2").lower()
        if end.isdigit():
            y2, m2 = int(end), _mnum(m.group("m2")) or 12
        else:
            y2, m2 = today.year, today.month
        d = (y2 - y1) * 12 + (m2 - m1) + 1
        if 0 < d < 12 * 45:
            months += d
    low = whole.lower()
    for n in re.findall(r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:\w+\s+){0,2}experience", low):
        months = max(months, int(float(n) * 12))
    for n in re.findall(r"(\d{1,2})\s*months?\s+(?:of\s+)?(?:\w+\s+){0,2}(?:experience|internship)", low):
        months = max(months, int(n))
    return round(months / 12, 1)


def level_from_years(years, whole):
    if re.search(r"\bfresh(er|ers| graduate)\b", whole.lower()) and years < 1:
        return "fresher"
    return "fresher" if years < 1 else "junior" if years < 3 else "mid" if years < 7 else "senior"


def find_titles(text, source):
    """Job titles written in the text, e.g. 'Marketing Executive', 'Senior Merchandiser'. Any field, no fixed list."""
    out = []
    for line in text.splitlines():
        line = re.sub(r"^" + _BULLET, "", line).strip()
        if line.isupper() and len(line) < 80:
            line = line.title()
        for m in TITLE_RE.finditer(line):
            words = m.group(1).split()
            while words and words[0].lower() in LEAD_WORDS - {"senior"}:
                words.pop(0)
            if not words or len(words) > 5:
                continue
            title = " ".join(words)
            if len(title) < 5 or title.lower() in {"head", "lead", "master", "expert", "fellow", "agent", "assistant", "associate", "intern", "trainee"}:
                continue
            out.append({"title": title, "source": source})
    seen, uniq = set(), []
    for t in out:
        if t["title"].lower() not in seen:
            seen.add(t["title"].lower()); uniq.append(t)
    return uniq


# ------------------------------------------------------------------ skills
NOISE = {"skills", "skill", "knowledge", "ability", "abilities", "experience", "strong", "good", "excellent", "basic", "familiar",
         "working", "proficient", "quick learner", "team player", "hard working", "etc", "others", "other", "more", "various",
         "relevant", "professional", "technical", "software", "tools", "computer", "soft skills", "none", "n/a", "year", "years",
         "bangla", "english", "bengali", "hindi", "arabic", "native", "fluent"}
_STOP_INSIDE = re.compile(r"\b(for|to|the|that|who|which|with|able|ability|capable|working|under|from|have|has|can|will|my)\b", re.I)
_LEADIN = re.compile(r".*\b(?:in|with|using|on|including|such as|like|via)\b[:\s]+(.+)$", re.I)
_LEADIN_WORD = re.compile(r"\b(?:in|with|using|on|including|such as|like|via)\b", re.I)
_NOISE_WORDS = {"basics", "basic", "expertise", "abilities", "ability", "projects", "knowledge", "skills", "learner", "awareness"}


def _items(line):
    line = re.sub(r"^" + _BULLET, "", line).strip()
    is_list = line.count(",") >= 2 and not _LEADIN_WORD.search(line.split(",")[0])
    if len(line.split()) > 6 and not is_list:
        m = _LEADIN.match(line)
        line = m.group(1) if m else (line.split(":", 1)[1] if ":" in line else "")
    elif ":" in line:
        line = line.split(":", 1)[1]
    out = []
    for p in re.split(r"[,;|•·]|\s+and\s+|\s{2,}", line):
        p = re.sub(r"\([^)]*\)", " ", p).strip(" .-:*\t").lower()
        p = re.sub(r"\s+", " ", p)
        if not (2 <= len(p) <= 30) or len(p.split()) > 4 or re.fullmatch(r"[\d\W]+", p):
            continue
        if p in NOISE or _STOP_INSIDE.search(p) or (set(p.split()) & _NOISE_WORDS):
            continue
        out.append(p)
    return out


def _vocabulary():
    seen, v = set(), []
    for f in K.FIELDS.values():
        for s in f["skills"]:
            if s not in seen:
                seen.add(s); v.append(s)
    for s in K.SOFT_SKILLS:
        if s not in seen:
            seen.add(s); v.append(s)
    return v


VOCAB = _vocabulary()


def find_skills(sections, whole, top_fields):
    low = whole.lower()
    found, seen = [], set()

    def add(s):
        if s not in seen and len(found) < 40:
            seen.add(s); found.append(s)

    for line in sections.get("skills", "").splitlines():       # written in the skills section: any field, any wording
        for it in _items(line):
            add(it)
    ranked = []                                                  # known skills found anywhere in the CV
    for s in VOCAB:
        if has(low, s):
            ranked.append((0 if any(s in K.FIELDS[f]["skills"] for f in top_fields) else 1, s))
    for _, s in sorted(ranked):
        add(s)
    if "c" not in seen and re.search(r"(python|java|php|c\+\+)[,\s]+c\b|\bc[,]\s*(c\+\+|python|java)", low):
        add("c")
    return found


# ------------------------------------------------------------------ fields
def score_fields(sections, edu, skills, titles, whole_low):
    scores = {}
    edu_low = edu["text"].lower()
    exp_low = sections.get("experience", "").lower()
    proj_low = (sections.get("projects", "") + "\n" + sections.get("certs", "")).lower()
    rest_low = (sections.get("summary", "") + "\n" + sections.get("skills", "") + "\n" + sections.get("top", "")).lower()
    for fid, f in K.FIELDS.items():
        s = 0.0
        s += min(len(hits(edu_low, f["keywords"])), 6) * 3
        s += min(len(hits(edu_low, f["degrees"])) + (1 if fid in edu["fields"] else 0), 2) * 8
        s += min(len(hits(exp_low, f["keywords"])), 8) * 2
        s += min(len(hits(proj_low, f["keywords"])), 6) * 1.5
        s += min(len(hits(rest_low, f["keywords"])), 10) * 1.0
        s += min(sum(1 for k in skills if k in f["skills"]), 8) * 1.5
        for t in titles:
            tl = t["title"].lower()
            if any(r["title"].lower() == tl for r in f["roles"]):
                s += 4
        if s > 0:
            scores[fid] = round(s, 1)
    return scores


def top_fields(scores):
    if not scores:
        return []
    ranked = sorted(scores.items(), key=lambda x: -x[1])
    best = ranked[0][1]
    return [(fid, sc) for fid, sc in ranked[:3] if sc >= 6 and sc >= 0.15 * best]


# ------------------------------------------------------------------ main entry
_ALIASES = [(r"\bai\s*(?:/|&|and)\s*ml\b", "ai machine learning"), (r"\bml\s*(?:/|&|and)\s*ai\b", "ai machine learning"),
            (r"\bms[\s-]excel\b", "microsoft excel"), (r"\bms[\s-]word\b", "microsoft word"), (r"\bms[\s-]powerpoint\b", "powerpoint"),
            (r"\bhuman\s+resources?\b", "human resource hr")]


def _alias(text):
    for rx, rep in _ALIASES:
        text = re.sub(rx, rep, text, flags=re.I)
    return text


def analyze(cv_text, profile=None, today=None):
    """cv_text: text of the CV ('' when there is none). profile: optional dict with headline, education, summary, experience."""
    profile = profile or {}
    text = _alias(cv_text or "")
    secs = split_sections(text)
    extra_edu = (profile.get("education") or "").strip()
    head = (profile.get("headline") or "").strip()
    summ = (profile.get("summary") or "").strip()
    if extra_edu:
        secs["education"] = (secs.get("education", "") + "\n" + extra_edu).strip()
    if head or summ:
        secs["summary"] = (secs.get("summary", "") + "\n" + head + "\n" + summ).strip()
    whole = (text + "\n" + extra_edu + "\n" + head + "\n" + summ).strip()
    low = whole.lower()

    edu = find_education(secs, whole)
    years = estimate_years(secs, whole, today)
    exp_label = (profile.get("experience") or "").lower()
    floor = {"fresher": 0, "0-1 years": 0, "1-3 years": 1, "3-5 years": 3, "5-10 years": 5, "10+ years": 10}.get(exp_label)
    if floor is not None and floor > years:
        years = float(floor)
    level = level_from_years(years, whole)
    if exp_label == "fresher":
        level = "fresher"

    cv_secs = split_sections(text)                    # titles come from the CV's own experience / objective, not from the profile page
    titles = find_titles(cv_secs.get("experience", ""), "cv") + find_titles(cv_secs.get("summary", ""), "cv")
    prof_titles = find_titles(head, "profile") if head else []
    if head and not prof_titles and 2 <= len(head.split()) <= 6:
        prof_titles = [{"title": head.title(), "source": "profile"}]   # "Junior software developer" typed on the profile page
    seen = {t["title"].lower() for t in titles}
    titles += [t for t in prof_titles if t["title"].lower() not in seen]

    prelim = score_fields(secs, edu, [], titles, low)
    prelim_top = [f for f, _ in top_fields(prelim)]
    evidence = _alias("\n".join(v for k, v in secs.items() if k != "other")).lower()
    skills = find_skills(secs, evidence, prelim_top)
    scores = score_fields(secs, edu, skills, titles, low)
    tops = top_fields(scores)
    return {
        "has_text": bool(whole),
        "education": {"level": edu["level"], "field": edu["field"], "fields": edu["fields"]},
        "years": years, "level": level,
        "titles": titles, "skills": skills,
        "fields": tops, "scores": scores,
        "sections": {k: v for k, v in secs.items() if k != "top"},
        "whole_low": low, "evidence_low": evidence,
    }
