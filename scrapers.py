"""One function per site type. Each returns a list of job dicts and never raises
for a single failed keyword: problems are reported through log()."""
import re, time, json, requests
from urllib.parse import quote_plus, urljoin, urlparse
from bs4 import BeautifulSoup
import re
from matcher import words

H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/124.0 Safari/537.36", "Accept-Language": "en-US,en;q=0.9"}
DELAY = 2.0  # polite pause between requests


def _s(v):
    if v is None: return ""
    s = str(v)
    return "" if s.lower() in ("nan", "nat", "none") else s.strip()


def fetch(url, render=False):
    time.sleep(DELAY)
    if render:
        return _render(url)
    r = requests.get(url, headers=H, timeout=25)
    r.raise_for_status()
    return r.text


def _render(url):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise RuntimeError("This site needs a real browser. Run once: pip install playwright  then  "
                           "playwright install chromium")
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        pg = b.new_page(user_agent=H["User-Agent"])
        pg.goto(url, wait_until="networkidle", timeout=45000)
        for _ in range(4):
            pg.mouse.wheel(0, 4000)
            pg.wait_for_timeout(600)
        html = pg.content()
        b.close()
    return html


def _place(loc):
    """'Dhaka' -> 'Dhaka, Bangladesh'; '' -> 'Bangladesh'; 'Dhaka, Bangladesh' stays as is."""
    loc = (loc or "").strip()
    return loc if "bangladesh" in loc.lower() else (loc + ", " if loc else "") + "Bangladesh"


# ---------------------------------------------------------------- LinkedIn
def linkedin(site, kws, loc, pages, log):
    out = []
    for kw in kws:
        log(f"LinkedIn: '{kw}'")
        for p in range(pages):
            try:
                url = ("https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
                       f"?keywords={quote_plus(kw)}&location={quote_plus(_place(loc))}"
                       f"&start={p * 25}")
                soup = BeautifulSoup(fetch(url), "html.parser")
                cards = soup.select("li")
                if not cards: break
                for li in cards:
                    a = li.select_one("a.base-card__full-link")
                    t = li.select_one(".base-search-card__title")
                    if not (a and t): continue
                    co = li.select_one(".base-search-card__subtitle")
                    lc = li.select_one(".job-search-card__location")
                    dt = li.select_one("time")
                    out.append(dict(source=site["name"], title=t.get_text(strip=True),
                                    company=co.get_text(strip=True) if co else "",
                                    location=lc.get_text(strip=True) if lc else "",
                                    deadline="", posted=dt.get("datetime", "") if dt else "",
                                    url=a["href"].split("?")[0], snippet=""))
            except Exception as e:
                log(f"  ! LinkedIn '{kw}' page {p + 1}: {e}")
                break
    return out


# ---------------------------------------------------------------- BDJobs (via python-jobspy)
def bdjobs(site, kws, loc, pages, log):
    try:
        from jobspy import scrape_jobs
    except ImportError:
        raise RuntimeError("BDJobs needs the jobspy library: pip install python-jobspy (Python 3.10+)")
    out = []
    for kw in kws:
        log(f"BDJobs: '{kw}'")
        try:
            df = scrape_jobs(site_name=["bdjobs"], search_term=kw, results_wanted=pages * 20)
        except Exception as e:
            log(f"  ! BDJobs '{kw}': {e}")
            continue
        for r in df.to_dict("records"):
            title, url = _s(r.get("title")), _s(r.get("job_url"))
            if not (title and url): continue
            out.append(dict(source=site["name"], title=title, company=_s(r.get("company")),
                            location=_s(r.get("location")), deadline="", posted=_s(r.get("date_posted"))[:10],
                            url=url, snippet=_s(r.get("description"))[:600]))
    return out


# ---------------------------------------------------------------- Generic (any site)
HREF_HINT = re.compile(r"(job-details|jobdetails?|/jobs?/|/job-|/vacanc|/career|/position|/details?/|/circular|/opening)", re.I)
SKIP_TEXT = re.compile(r"^(log ?in|sign ?(in|up)|register|browse|view all|more|home|post a job|all jobs|"
                       r"apply( now)?|contact|about|blog|news|pricing|employer|candidate)\b", re.I)


def _jsonld(soup, base, name):
    out = []
    for s in soup.find_all("script", type="application/ld+json"):
        try: data = json.loads(s.string or "")
        except Exception: continue
        items = data if isinstance(data, list) else (data.get("@graph") or [data]) if isinstance(data, dict) else []
        for it in items:
            if isinstance(it, dict) and it.get("@type") == "JobPosting" and it.get("title"):
                org = it.get("hiringOrganization") or {}
                addr = ((it.get("jobLocation") or {}) if isinstance(it.get("jobLocation"), dict) else {}).get("address", {})
                out.append(dict(source=name, title=_s(it["title"]), company=_s(org.get("name") if isinstance(org, dict) else org),
                                location=_s(addr.get("addressLocality") if isinstance(addr, dict) else ""),
                                deadline=_s(it.get("validThrough"))[:10], posted=_s(it.get("datePosted"))[:10],
                                url=_s(it.get("url")) or base, snippet=_s(it.get("description"))[:400]))
    return out


def _anchors(soup, base, name, pattern):
    out, seen = [], set()
    pat = re.compile(pattern) if pattern else HREF_HINT
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith(("#", "javascript:", "mailto:", "tel:")): continue
        full = urljoin(base, href).split("#")[0]
        if full in seen or full.rstrip("/") == base.rstrip("/"): continue
        if not pat.search(href): continue
        text = " ".join(a.get_text(" ", strip=True).split())
        if not (6 <= len(text) <= 160) or SKIP_TEXT.match(text): continue
        seen.add(full)
        box = a.find_parent(["article", "li", "tr", "div"]) or a
        out.append(dict(source=name, title=text, company="", location="", deadline="", posted="", url=full,
                        snippet=" ".join(box.get_text(" ", strip=True).split())[:400]))
    return out


def _relevant(job, kws, skills=()):
    """For sites that list every job: keep a job if it mentions a word of any searched title, or any skill.
    Works for any profession; a title made only of level words (e.g. 'Manager') falls back to those words."""
    ws = set()
    for k in kws:
        ws.update(words(k) or re.findall(r"[a-z0-9+#.]{3,}", k.lower()))
    ws.update(s.lower() for s in skills if s)
    text = f"{job['title']} {job['snippet']}".lower()
    return any(w in text for w in ws)


def generic(site, kws, loc, pages, log):
    name, tpl, render = site["name"], site["url"], bool(site.get("render"))
    has_kw, has_page = "{keyword}" in tpl, "{page}" in tpl
    tpl = tpl.replace("{location}", quote_plus(loc or ""))
    urls = []
    for kw in (kws if has_kw else [""]):
        for p in (range(1, pages + 1) if has_page else [1]):
            urls.append((kw, tpl.replace("{keyword}", quote_plus(kw)).replace("{page}", str(p))))
    out = []
    for kw, url in urls:
        log(f"{name}: {url}")
        try:
            html = fetch(url, render)
            soup = BeautifulSoup(html, "html.parser")
            found = _jsonld(soup, url, name) + _anchors(soup, url, name, site.get("link_pattern", ""))
            if not found:
                log(f"  ! {name}: no job links found on this page (site may need 'JavaScript' mode or a link pattern)")
            out += found
        except Exception as e:
            log(f"  ! {name}: {e}")
    if site.get("filter", not has_kw):
        before = len(out)
        out = [j for j in out if _relevant(j, kws, site.get("skills") or ())]
        log(f"  {name}: kept {len(out)} of {before} that match your keywords")
    return out


SCRAPERS = {"linkedin": linkedin, "bdjobs": bdjobs, "generic": generic}
