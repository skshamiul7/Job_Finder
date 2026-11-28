"""A copy of the app with SIMULATED job sites, used by test_mobile.py. Do not use for real searching."""
import json, time, tempfile
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
os.environ["JOBFINDER_TEST_SQLITE"] = "1"
os.environ["FLASK_SECRET_KEY"] = "test-only-secret-key"
import scrapers
LOG = os.environ["QUERY_LOG"]
JOBS = {
 "merchandiser": [("Assistant Merchandiser","Fashion Tex Ltd","Gazipur","buyer communication costing TNA sampling AQL excel"),("Merchandiser (Knit)","Sparrow Apparels","Dhaka","buyer follow-up, costing and shipment"),("Compliance Officer","Ananta Garments","Dhaka","BSCI audit labor law compliance")],
 "marketing": [("Marketing Executive","Grameenphone Ltd","Dhaka","campaign planning, market research, communication, excel"),("Business Development Executive","Pathao","Dhaka","client acquisition, negotiation, communication"),("Digital Marketing Officer","Chaldal","Dhaka","seo social media content google ads")],
 "florist": [("Florist","Petals BD","Dhaka","arrange flowers serve customers"),("Flower Shop Assistant","Blooms","Chattogram","sell flowers")],
 "python": [("Python Developer","Brain Station 23","Dhaka","python django mysql git rest api"),("Junior Software Engineer","Kaz Software","Dhaka","python javascript git mysql"),("Civil Engineer","Beta Builders","Dhaka","autocad site supervision")],
}
def spy(site, kws, loc, pages, log):
    open(LOG,"a").write(json.dumps({"site":site["name"],"queries":list(kws),"loc":loc,"skills":site.get("skills")})+"\n")
    log(f"{site['name']}: {kws}")
    time.sleep(0.6)
    out=[]
    for q in kws:
        for key, rows in JOBS.items():
            if key in q.lower() or any(key in (s or "").lower() for s in (site.get("skills") or [])) and False:
                for i,(t,c,l,d) in enumerate(rows):
                    out.append(dict(source=site["name"],title=t,company=c,location=l,deadline="",posted="2026-11-18",url=f"https://example.com/{site['name']}/{key}/{i}",snippet=d))
    return out
scrapers.SCRAPERS.update(bdjobs=spy, linkedin=spy, generic=spy)
tmp = tempfile.mkdtemp(); os.chdir(tmp)
import db; db.DB = os.path.join(tmp, "test.db")
import app; app.app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5099")))
