"""Sweep public job-board feeds (aggregators covering thousands of companies) for recent postings
that pass the title and location filters in config.json. Complements scan_ats.py, which only sees companies listed in boards.json.

Usage: python3 scripts/scan_feeds.py [--days 7] [--out scratch/feeds.json] [--only arbeitnow,hn]
Default feeds come from search.feeds in config.json. Available: swissdevjobs, arbeitnow, himalayas, jobicy, remoteok, remotive, workingnomads, hn (Who is hiring).
Companies already in the tracker, form queue, blocklist or claims are dropped (company_guard), and the
same company + title from several feeds is printed once. Read-only; no application is made here.
Every lead still has to pass `company_guard.py check` and `claim.py claim` before applying.
"""
import argparse, concurrent.futures as cf, datetime, html, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from company_guard import norm, taken  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--days", type=int, default=7)
p.add_argument("--out", default=None)
p.add_argument("--only", default=None, help="comma-separated feed names")
p.add_argument("--all", action="store_true", help="include companies already in the tracker")
a = p.parse_args()

NOW = datetime.datetime.now(datetime.timezone.utc)
SINCE = NOW - datetime.timedelta(days=a.days)
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36"

from config import SEARCH  # noqa: E402

TITLE_OK = re.compile(SEARCH["title_ok"], re.I)
TITLE_NO = re.compile(SEARCH["title_no"], re.I)
LOC_OK = re.compile(SEARCH["loc_ok"], re.I)


def get(url):
    r = subprocess.run(["curl", "-s", "-m", "30", "-L", "-A", UA, "-H", "Accept: application/json", url],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"curl exit {r.returncode}")
    return json.loads(r.stdout)


def ts(v):
    if v in (None, ""):
        return None
    try:
        if isinstance(v, (int, float)) or str(v).isdigit():
            return datetime.datetime.fromtimestamp(int(v), datetime.timezone.utc)
        d = datetime.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)
    except Exception:
        return None


def job(feed, company, title, loc, date, url, extra=""):
    return dict(feed=feed, company=(company or "").strip(), title=html.unescape(title or "").strip(),
                loc=loc or "", date=ts(date), url=url, extra=extra)


def swissdevjobs():
    out = []
    for j in get("https://swissdevjobs.ch/api/jobsLight"):
        if j.get("isPaused"):
            continue
        sal = f"CHF {j['annualSalaryFrom']}-{j['annualSalaryTo']}" if j.get("annualSalaryFrom") else ""
        out.append(job("swissdevjobs", j.get("company"), j.get("name"),
                       f"{j.get('actualCity') or j.get('cityCategory')}, Switzerland ({j.get('workplace', '')})",
                       j.get("activeFrom"), "https://swissdevjobs.ch/jobs/" + j.get("jobUrl", ""),
                       f"{sal} {j.get('expLevel', '')} lang={j.get('language', '')} {','.join(j.get('technologies') or [])[:60]}"))
    return out


def arbeitnow():
    out = []
    for page in range(1, 6):
        d = get(f"https://www.arbeitnow.com/api/job-board-api?page={page}")
        rows = d.get("data") or []
        for j in rows:
            out.append(job("arbeitnow", j.get("company_name"), j.get("title"),
                           j.get("location", "") + (", Remote" if j.get("remote") else ""), j.get("created_at"), j.get("url")))
        if not rows or (ts(rows[-1].get("created_at")) or NOW) < SINCE:
            break
    return out


def himalayas():
    out = []
    queries, countries = SEARCH["himalayas_queries"], SEARCH["himalayas_countries"]
    urls = [f"https://himalayas.app/jobs/api/search?q={q.replace(' ', '%20')}&country={c.replace(' ', '%20')}&sort=recent&page={pg}"
            for q in queries for c in countries for pg in (1, 2)]
    with cf.ThreadPoolExecutor(6) as ex:
        for d in ex.map(lambda u: _safe(get, u), urls):
            for j in (d or {}).get("jobs", []):
                loc = ", ".join(j.get("locationRestrictions") or []) or "Worldwide remote"
                out.append(job("himalayas", j.get("companyName"), j.get("title"), loc + ", Remote", j.get("pubDate"),
                               j.get("applicationLink"), " ".join(j.get("seniority") or [])))
    return out


def jobicy():
    out = []
    for geo in SEARCH["jobicy_geos"]:
        d = _safe(get, f"https://jobicy.com/api/v2/remote-jobs?count=100&geo={geo}&industry=dev") or {}
        for j in d.get("jobs", []):
            sal = f"{j.get('salaryCurrency', '')} {j.get('salaryMin', '')}-{j.get('salaryMax', '')}" if j.get("salaryMin") else ""
            out.append(job("jobicy", j.get("companyName"), j.get("jobTitle"), f"{j.get('jobGeo', '')}, Remote",
                           j.get("pubDate"), j.get("url"), f"{j.get('jobLevel', '')} {sal}"))
    return out


def remoteok():
    out = []
    for j in get("https://remoteok.com/api")[1:]:
        sal = f"USD {j['salary_min']}-{j['salary_max']}" if j.get("salary_min") else ""
        out.append(job("remoteok", j.get("company"), j.get("position"), (j.get("location") or "Worldwide") + ", Remote",
                       j.get("date"), j.get("url"), sal))
    return out


def remotive():
    d = get("https://remotive.com/api/remote-jobs?category=software-dev")
    return [job("remotive", j.get("company_name"), j.get("title"), f"{j.get('candidate_required_location', '')}, Remote",
                j.get("publication_date"), j.get("url"), j.get("salary") or "") for j in d.get("jobs", [])]


def workingnomads():
    return [job("workingnomads", j.get("company_name"), j.get("title"), f"{j.get('location', '')}, Remote",
                j.get("pub_date"), j.get("url"), j.get("category_name", ""))
            for j in get("https://www.workingnomads.com/api/exposed_jobs/") if j.get("category_name") in ("Development", "Data", "Sysadmin", None)]


def hn():
    """Comments in the latest 'Ask HN: Who is hiring?' thread. Format is free text: 'Company | Role | Location | ...'."""
    s = get("https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=10")
    story = next((h for h in s.get("hits", []) if "who is hiring" in (h.get("title") or "").lower()), None)
    if not story:
        return []
    out, page = [], 0
    while page < 10:
        d = get(f"https://hn.algolia.com/api/v1/search?tags=comment,story_{story['objectID']}&hitsPerPage=500&page={page}")
        for c in d.get("hits", []):
            if c.get("parent_id") != int(story["objectID"]):
                continue  # replies, not postings
            text = html.unescape(re.sub(r"<[^>]+>", " ", c.get("comment_text") or ""))
            first = text.strip().split("\n")[0][:300]
            parts = [x.strip() for x in first.split("|")]
            if len(parts) < 2:
                continue
            out.append(job("hn", parts[0], " | ".join(parts[1:3]), first, c.get("created_at"),
                           f"https://news.ycombinator.com/item?id={c['objectID']}"))
        page += 1
        if page >= d.get("nbPages", 0):
            break
    return out


def _safe(f, *args):
    try:
        return f(*args)
    except Exception:
        return None


FEEDS = dict(swissdevjobs=swissdevjobs, arbeitnow=arbeitnow, himalayas=himalayas, jobicy=jobicy,
             remoteok=remoteok, remotive=remotive, workingnomads=workingnomads, hn=hn)
names = a.only.split(",") if a.only else SEARCH["feeds"]

known = set()
if not a.all:
    known = {k for k, _, _ in taken()}
    for x in json.load(open(os.path.join(ROOT, "automation", "applications.json"))):
        known.add(norm(x.get("company")))  # skipped / needs_you too: no need to look again

results, stats, seen = [], {}, set()
with cf.ThreadPoolExecutor(len(names)) as ex:
    futs = {ex.submit(FEEDS[n]): n for n in names}
    for f in cf.as_completed(futs):
        n = futs[f]
        try:
            jobs = f.result()
        except Exception as e:
            stats[n] = f"ERROR {str(e)[:60]}"
            continue
        kept = 0
        for j in jobs:
            if j["date"] and j["date"] < SINCE:
                continue
            t, loc = j["title"], j["loc"]
            if not TITLE_OK.search(t) or TITLE_NO.search(t):
                continue
            if not LOC_OK.search(loc):
                continue
            key = norm(j["company"])
            if not key or key in known:
                continue
            dedup = (key, norm(t))
            if dedup in seen:
                continue
            seen.add(dedup)
            kept += 1
            results.append(j)
        stats[n] = f"{len(jobs)} postings, {kept} new"

results.sort(key=lambda r: r["date"] or NOW, reverse=True)
print("feeds: " + "; ".join(f"{n}={stats.get(n)}" for n in names))
print(f"new leads: {len(results)} from {len({norm(r['company']) for r in results})} companies not yet in the tracker\n")
for r in results:
    d = r["date"].strftime("%Y-%m-%d") if r["date"] else "?"
    print(f"{d} | {r['feed']} | {r['company']} | {r['title'][:80]} | {r['loc'][:60]} | {r['extra'][:70]} | {r['url']}")
if a.out:
    json.dump([{**r, "date": r["date"].isoformat() if r["date"] else None} for r in results], open(a.out, "w"), indent=1)
