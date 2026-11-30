"""One application per company, ever.

Usage:
  python3 scripts/company_guard.py check "<Company name>" [--url <posting or apply url>]
      exit 0 = OK to apply, exit 1 = already applied/queued (prints the existing entry)
  python3 scripts/company_guard.py list      # all blocked company keys

A company counts as taken if it appears in automation/applications.json with status
applied / interview_requested / assessment / rejected / offer, OR in automation/form-queue.json,
OR is on automation/blocklist.json (never apply, e.g. current employer), OR has a live claim in automation/claims/ (see scripts/claim.py). Claims still "claimed" after
6 hours are treated as abandoned (crashed run). --exclude-claim <id> ignores the caller's own claim.
--ignore-queue skips form-queue entries (used by claim.py: the queue is a to-do list, not an application).
Matching uses a normalized company name AND the company's domain / ATS board slug.
"""
import json, re, sys, os
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAKEN = {"applied", "interview", "interview_requested", "assessment", "rejected", "offer"}
SUFFIX = r"\b(ag|gmbh|sa|sarl|inc|ltd|llc|labs?|ai|technologies|technology|group|holding|digital|io|hq)\b"

def norm(name):
    s = (name or "").lower()
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = re.sub(SUFFIX, " ", s)
    return re.sub(r"\s+", "", s)

def url_key(u):
    if not u or "@" in u and "/" not in u:
        if not u or "@" not in u:
            return None
        dom = u.split("@")[-1].lower()
        # Shared inboxes of job boards / free mail say nothing about the hiring company.
        shared = ("devitjobs.com", "swissdevjobs.ch", "gmail.com", "outlook.com", "hotmail.com", "proton.me", "protonmail.com", "gmx.ch", "gmx.de", "bluewin.ch")
        if any(dom == d or dom.endswith("." + d) for d in shared):
            return None
        return dom.split(".")[-2]
    p = urlparse(u if "://" in u else "https://" + u)
    host, parts = p.netloc.lower(), [x for x in p.path.split("/") if x]
    # Job boards / aggregators: the domain says nothing about the company, so no URL key.
    aggregators = ("swissdevjobs.ch", "jobs.ch", "jobup.ch", "freehire.me", "startupticker.ch", "joinup.ch",
                   "wellfound.com", "news.ycombinator.com", "hnhiring.com", "linkedin.com", "indeed.com",
                   "glassdoor.com", "jobgether.com", "datacareer.ch", "startup.jobs")
    if any(host == a or host.endswith("." + a) for a in aggregators):
        return None
    # Personio (<company>.jobs.personio.de/.com, paths /job/<id>) and Oracle Recruiting (<tenant>.fa.<dc>.oraclecloud.com) put the company in the subdomain.
    if "personio" in host or host.endswith("oraclecloud.com") or host.endswith("oraclecloud.eu"):
        return norm(host.split(".")[0])
    # jobs.workable.com/view/<posting id>/... has no company slug in the path (every posting keyed as "view").
    if host == "jobs.workable.com":
        return None
    ats = ("ashbyhq.com", "greenhouse.io", "lever.co", "smartrecruiters.com", "workable.com", "recruitee.com", "join.com", "gem.com")
    if any(a in host for a in ats) and parts:
        return norm(parts[0] if parts[0] not in ("jobs", "j", "o") else (parts[1] if len(parts) > 1 else ""))
    if host.endswith("teamtailor.com") or host.endswith("hibob.com") or host.endswith("myworkdayjobs.com"):
        return norm(host.split(".")[0])
    # Workday's other URL form: wd1.myworkdaysite.com/recruiting/<tenant>/<site>/job/... (tenant in the path, not the host).
    if host.endswith("myworkdaysite.com") and len(parts) > 1 and parts[0] == "recruiting":
        return norm(parts[1])
    bits = host.replace("www.", "").replace("careers.", "").replace("jobs.", "").split(".")
    return norm(bits[-2] if len(bits) >= 2 else bits[0])

STALE_SECONDS = 6 * 3600

def taken(exclude_claim=None, include_queue=True):
    import glob, time
    out = []
    bp = os.path.join(ROOT, "automation/blocklist.json")
    if os.path.exists(bp):
        for b in json.load(open(bp)):
            entry = {**b, "status": "BLOCKLISTED (" + b.get("reason", "") + ")", "role": "any"}
            out.append((norm(b.get("company")), None, entry))
            for d in b.get("domains", []):
                out.append((norm(b.get("company")), url_key("https://" + d), entry))
    for f in glob.glob(os.path.join(ROOT, "automation/claims/*.json")):
        c = json.load(open(f))
        if c.get("id") == exclude_claim:
            continue
        if c.get("status") == "claimed" and time.time() - c.get("claimed_at_epoch", 0) > STALE_SECONDS:
            continue
        out.append((norm(c.get("company")), url_key(c.get("url")), {**c, "status": "claimed by " + c.get("runner", "?")}))
    apps = json.load(open(os.path.join(ROOT, "automation/applications.json")))
    for a in apps:
        if a.get("status") in TAKEN:
            out.append((norm(a.get("company")), url_key(a.get("url_or_email")), a))
    qp = os.path.join(ROOT, "automation/form-queue.json")
    if include_queue and os.path.exists(qp):
        for q in json.load(open(qp)):
            out.append((norm(q.get("company")), url_key(q.get("apply") or q.get("url")), {**q, "status": "queued"}))
    # "ADG (Accelera Digital Group)": also match "ADG" and "Accelera Digital Group" (17 Oct: a 3-letter name slipped through)
    extra = []
    for n, k, a in out:
        m = re.match(r"\s*([^()]+?)\s*\(([^()]+)\)", a.get("company") or "")
        if m:
            for alias in m.groups():
                if norm(alias) and norm(alias) != n:
                    extra.append((norm(alias), k, a))
    return out + extra

def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "list":
        for n, k, a in taken(): print(n, k, a.get("status"), a.get("company"))
        return 0
    if len(sys.argv) < 3 or sys.argv[1] != "check":
        print(__doc__); return 2
    name = norm(sys.argv[2]); key = None
    excl = sys.argv[sys.argv.index("--exclude-claim") + 1] if "--exclude-claim" in sys.argv else None
    if "--url" in sys.argv: key = url_key(sys.argv[sys.argv.index("--url") + 1])
    for n, k, a in taken(excl, include_queue="--ignore-queue" not in sys.argv):
        if (name and (n == name or (len(name) > 3 and len(n) > 3 and (name in n or n in name)))) or (key and k and key == k):
            print(f"BLOCKED: already {a.get('status')} at {a.get('company')} ({a.get('role')})")
            return 1
    print("OK"); return 0

if __name__ == "__main__":
    sys.exit(main())
