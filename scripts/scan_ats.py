"""Sweep public Ashby / Greenhouse / Lever job boards for recent postings that pass the title and location filters in config.json.

Usage: python3 scripts/scan_ats.py [--days 7] [--boards automation/boards.json] [--out scratch/scan.json]
Prints candidates (title/location/date/url) from boards whose company is not already in the tracker,
form queue or claims (company_guard). Pure read-only network use; no application is made here.
"""
import argparse, concurrent.futures as cf, datetime, json, os, re, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = argparse.ArgumentParser()
p.add_argument("--days", type=int, default=7)
p.add_argument("--boards", default=os.path.join(ROOT, "automation", "boards.json"))
p.add_argument("--out", default=None)
p.add_argument("--all", action="store_true", help="include companies already in the tracker")
a = p.parse_args()

since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=a.days)
boards = json.load(open(a.boards))

sys.path.insert(0, os.path.join(ROOT, "scripts"))
from config import SEARCH  # noqa: E402

TITLE_OK = re.compile(SEARCH["title_ok"], re.I)
TITLE_NO = re.compile(SEARCH["title_no"], re.I)
LOC_OK = re.compile(SEARCH["loc_ok"], re.I)


def fetch(url):
    # curl instead of urllib: some Python installs on macOS ship without root certificates.
    r = subprocess.run(["curl", "-s", "-f", "-m", "25", "-L", "-A", "Mozilla/5.0 (job-scan)", url], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"curl exit {r.returncode}")
    return json.loads(r.stdout)


def ashby(slug):
    d = fetch(f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true")
    out = []
    for j in d.get("jobs", []):
        if not j.get("isListed", True):
            continue
        loc = j.get("location") or ""
        secs = j.get("secondaryLocations") or []
        loc = ", ".join([loc] + [s.get("location", "") for s in secs])
        if j.get("isRemote"):
            loc += ", Remote"
        out.append(dict(title=j.get("title"), loc=loc, date=j.get("publishedAt"), url=j.get("jobUrl"),
                        comp=(j.get("compensation") or {}).get("compensationTierSummary"), apply=j.get("applyUrl")))
    return out


def greenhouse(slug):
    d = fetch(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")
    return [dict(title=j.get("title"), loc=(j.get("location") or {}).get("name", ""),
                 date=j.get("first_published") or j.get("updated_at"), url=j.get("absolute_url"))
            for j in d.get("jobs", [])]


def lever(slug):
    d = fetch(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    out = []
    for j in d:
        cats = j.get("categories") or {}
        loc = ", ".join(filter(None, [cats.get("location")] + (j.get("allLocations") or []) + [cats.get("commitment")]))
        out.append(dict(title=j.get("text"), loc=loc, url=j.get("hostedUrl"),
                        date=datetime.datetime.fromtimestamp(j["createdAt"] / 1000, datetime.timezone.utc).isoformat()))
    return out


FETCHERS = {"ashby": ashby, "greenhouse": greenhouse, "lever": lever}


def parse_date(s):
    if not s:
        return None
    try:
        return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def scan(item):
    kind, slug = item
    try:
        jobs = FETCHERS[kind](slug)
    except Exception as e:
        return kind, slug, None, str(e)[:80]
    return kind, slug, jobs, None


tracker = json.load(open(os.path.join(ROOT, "automation", "applications.json")))
queue = json.load(open(os.path.join(ROOT, "automation", "form-queue.json")))
known = {x["company"].lower() for x in tracker} | {x["company"].lower() for x in queue}
tracker_slugs = set()
for x in tracker + queue:
    for pat in (r"jobs\.ashbyhq\.com/([^/?]+)", r"greenhouse\.io/([^/?]+)", r"jobs\.lever\.co/([^/?]+)"):
        m = re.search(pat, x.get("url_or_email") or x.get("url") or x.get("apply") or "")
        if m:
            tracker_slugs.add(m.group(1).lower())

items = [(k, s) for k, slugs in boards.items() for s in slugs if a.all or s.lower() not in tracker_slugs]
results, errors, total, kept = [], [], 0, 0
with cf.ThreadPoolExecutor(16) as ex:
    for kind, slug, jobs, err in ex.map(scan, items):
        if err:
            errors.append((kind, slug, err))
            continue
        total += len(jobs)
        for j in jobs:
            dt = parse_date(j.get("date"))
            if dt and dt < since:
                continue
            t = j.get("title") or ""
            if not TITLE_OK.search(t) or TITLE_NO.search(t):
                continue
            if not LOC_OK.search(j.get("loc") or ""):
                continue
            kept += 1
            results.append(dict(board=kind, slug=slug, **j))

results.sort(key=lambda r: r.get("date") or "", reverse=True)
new_boards = {}
for r in results:
    new_boards.setdefault(r["slug"], []).append(r)
print(f"boards={len(items)} errors={len(errors)} postings={total} kept={kept}")
for e in errors:
    print("ERR", *e)
for slug, rs in new_boards.items():
    print(f"\n## {rs[0]['board']}:{slug}")
    for r in rs:
        print(f"  {r['date'][:10] if r.get('date') else '?'} | {r['title']} | {r['loc'][:70]} | {r.get('comp') or ''} | {r['url']}")
if a.out:
    json.dump(results, open(a.out, "w"), indent=1)
