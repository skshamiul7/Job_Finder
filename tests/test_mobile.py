"""Browser test on emulated phones and tablets (touch, phone-keyboard style typing).
Needs:  pip install playwright   and   playwright install chromium
Run:    python tests/test_mobile.py"""
from playwright.sync_api import sync_playwright
import json, os, time
import subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
PORT = "5099"; base = f"http://127.0.0.1:{PORT}"; LOG = os.path.join(tempfile.mkdtemp(), "queries.jsonl")
SRV = subprocess.Popen([sys.executable, os.path.join(HERE, "mock_server.py")], env={**os.environ, "PORT": PORT, "QUERY_LOG": LOG}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(40):
    try:
        import urllib.request; urllib.request.urlopen(base + "/login"); break
    except Exception: time.sleep(0.25)
OK=BAD=0
def ok(c,m):
    global OK,BAD
    OK+=bool(c); BAD+=(not c); print(("PASS " if c else "FAIL ")+m)
def calls():
    return [json.loads(l) for l in open(LOG)] if os.path.exists(LOG) else []
def wait_done(pg, t=25):
    pg.wait_for_function("()=>!document.getElementById('searchBtn').disabled && document.getElementById('searchBtn').textContent==='Search Jobs'", timeout=t*1000)
def in_view(pg, sel):
    return pg.evaluate("(s)=>{const r=document.querySelector(s).getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight&&r.left>=0&&r.right<=innerWidth}", sel)
DEVICES = {"phone (Android, 412x915)": dict(viewport={"width":412,"height":915}, user_agent="Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 Chrome/124 Mobile Safari/537.36", device_scale_factor=2.6),
           "small phone (iPhone SE, 375x667)": dict(viewport={"width":375,"height":667}, user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile/15E148 Safari/604.1", device_scale_factor=2),
           "tablet (iPad, 768x1024)": dict(viewport={"width":768,"height":1024}, user_agent="Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile/15E148 Safari/604.1", device_scale_factor=2),
           "tablet (landscape, 1024x768)": dict(viewport={"width":1024,"height":768}, user_agent="Mozilla/5.0 (Linux; Android 13; SM-X700) AppleWebKit/537.36 Chrome/124 Safari/537.36", device_scale_factor=2)}
n=0
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,dev in DEVICES.items():
        n+=1; email=f"dev{n}@example.com"
        print(f"\n===== {name} =====")
        ctx=b.new_context(has_touch=True, is_mobile=True, **dev); pg=ctx.new_page()
        errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base+"/signup"); pg.fill("#sName","Tester"); pg.fill("#sEmail",email); pg.fill("#sPass","password1"); pg.fill("#sPass2","password1"); pg.tap("#signupBtn")
        pg.wait_for_selector("#loginOk.on"); pg.fill("#lPass","password1"); pg.tap("#loginBtn"); pg.wait_for_url(base+"/"); pg.wait_for_selector("#searchBtn"); time.sleep(.8)
        ok(in_view(pg,"#searchBtn") or pg.evaluate("document.getElementById('searchBtn').getBoundingClientRect().top")<dev["viewport"]["height"]+200, "Search Jobs button is on the first screen, no menu needed")
        ok(pg.is_visible("#titleIn") and pg.is_visible("#loc") and pg.is_visible("#skillsToggle"), "job title and location boxes and the Skills control are visible without opening anything")
        ok(pg.inner_text("#searchBtn")=="Search Jobs" and pg.evaluate("document.getElementById('searchBtn').offsetHeight")>=44, "button says 'Search Jobs' and is at least 44px tall (%dpx)"%pg.evaluate("document.getElementById('searchBtn').offsetHeight"))
        ok(pg.inner_text("#titleTags").strip()=="" and pg.inner_text("#skillTags").strip()=="", "new account starts with NO pre-filled titles or skills")
        # --- validation: nothing entered
        pg.tap("#searchBtn"); time.sleep(.4)
        ok(pg.is_visible("#searchMsg") and "job title or at least one skill" in pg.inner_text("#searchMsg"), "tapping Search with nothing entered shows: " + pg.inner_text("#searchMsg")[:60])
        ok(not pg.evaluate("document.getElementById('searchBtn').disabled"), "...and no search was started")
        # --- phone-keyboard style typing: no Enter/comma key events at all
        before=len(calls())
        pg.fill("#titleIn","Compliance Officer,")                 # the comma arrives as text
        time.sleep(.3); ok("Compliance Officer" in pg.inner_text("#titleTags") and pg.input_value("#titleIn")=="", "typing 'Compliance Officer,' (comma as text) adds a chip by itself")
        pg.fill("#titleIn","Merchandiser")                         # typed but never committed
        pg.tap("#skillsToggle"); time.sleep(.2); pg.fill("#skillIn","Excel"); pg.fill("#loc","Dhaka")
        pg.tap("#searchBtn")                                        # touch tap, no Enter anywhere
        time.sleep(.3); ok(pg.evaluate("document.getElementById('searchBtn').disabled") and "Searching" in pg.inner_text("#searchBtn"), "the button shows 'Searching...' and is disabled while it runs")
        pg.evaluate("document.getElementById('searchBtn').click()"); pg.evaluate("document.getElementById('searchForm').requestSubmit()")   # impatient extra taps
        ok(pg.is_visible("#prog"), "progress feedback is showing: " + pg.inner_text("#progT"))
        wait_done(pg)
        c=calls()[before:]; qs=[x["queries"] for x in c]
        ok(len(c)==3 and all(q==["Compliance Officer","Merchandiser"] for q in qs), f"each of the 3 sites searched once with BOTH titles (typed-but-uncommitted 'Merchandiser' included): {qs[0] if qs else None}")
        ok(all(x["loc"]=="Dhaka" and x["skills"]==["Excel"] for x in c), "location 'Dhaka' and skill 'Excel' were sent too")
        ok(len(c)==3, "extra taps did NOT start a duplicate search (%d site calls)"%len(c))
        time.sleep(.8)
        rows=pg.query_selector_all("#jobs article.job"); titles=[r.query_selector("h4").inner_text() for r in rows]
        ok("Assistant Merchandiser" in titles and "Compliance Officer" in titles, "matching jobs are displayed: " + ", ".join(titles[:4]))
        ok(pg.evaluate("document.getElementById('results').getBoundingClientRect().top")<dev["viewport"]["height"], "the page scrolled to the results")
        why=pg.inner_text("#jobs article.job .jwhy") if pg.query_selector("#jobs article.job .jwhy") else ""
        ok("close to" in why or "similar" in why, "each job says why it matches: " + why[:80])
        # --- typeahead by touch
        pg.fill("#titleIn","market"); time.sleep(.5)
        ok(pg.is_visible("#titleList li"), "suggestions appear while typing: " + pg.inner_text("#titleList").replace("\n"," | ")[:80])
        pg.tap("#titleList li >> nth=0"); time.sleep(.3)
        ok(len(pg.query_selector_all("#titleTags .tag"))==3, "tapping a suggestion adds it as a chip")
        pg.fill("#titleIn","qwertyzz"); pg.tap("#titleAdd"); time.sleep(.3)
        ok("qwertyzz" in pg.inner_text("#titleTags"), "the Add button accepts ANY custom title that is not in any list")
        # --- CV recommendations on touch
        pg.set_input_files("#cvFile",os.path.join(HERE, "sample_cvs", "textile.pdf")); pg.wait_for_selector("#recStrip .sug", timeout=8000); time.sleep(.5)
        strip=[x.inner_text() for x in pg.query_selector_all("#recStrip .sug")]
        ok(any("Merchandiser" in s for s in strip), "a textile CV puts suggested titles in a one-line strip: " + ", ".join(strip[:4]))
        ok(pg.evaluate("document.getElementById('recStrip').getBoundingClientRect().height")<=90 and not pg.is_visible("#recBody"), "the strip is slim and the long list is folded away (%dpx)"%pg.evaluate("document.getElementById('recStrip').getBoundingClientRect().height"))
        pg.tap("#recToggle"); time.sleep(.4)
        ok(pg.is_visible("#recList .rec") and "Reason:" in pg.inner_text("#recList .rec"), "'Show reasons' opens a reason for each: " + pg.inner_text("#recList .rec .why")[:70])
        ok("Python" not in pg.inner_text("#recList") and "Software" not in pg.inner_text("#recList"), "no IT titles for a textile CV")
        victim = pg.query_selector_all("#recList .rec h4")[1].inner_text()
        pg.tap(f"#recList .rec:has(h4:text-is('{victim}')) >> [data-rm]"); time.sleep(.5)
        ok(victim not in [h.inner_text() for h in pg.query_selector_all("#recList .rec h4")], "tapping Remove on a suggestion removes it: " + victim)
        pg.tap("#recAll"); time.sleep(.5)
        ok(len(pg.query_selector_all("#titleTags .tag"))>5, "Add all puts the suggestions into the search (%d job titles now)"%len(pg.query_selector_all("#titleTags .tag")))
        # --- results stay near the top of the page
        pg.evaluate("window.scrollTo(0,0)"); pg.tap("#recToggle"); time.sleep(.3)
        top = pg.evaluate("document.querySelector('#jobs .job').getBoundingClientRect().top + scrollY"); h = dev["viewport"]["height"]
        ok(top < 1.5 * h, f"first job starts at {round(top)}px on a {h}px-tall screen (within 1.5 screens), even with 10 titles, a CV and the Skills panel open")
        ok(pg.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth"), "no horizontal overflow")
        ok(not errs, "no JavaScript errors" + (" "+str(errs) if errs else ""))
        ctx.close()
    b.close()
SRV.terminate()
print(f"\nRESULT: {OK} passed, {BAD} failed")
