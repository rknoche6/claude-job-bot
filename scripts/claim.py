"""Reserve a company on GitHub before applying, so two runs (Mac + cloud) can never apply to the same company.

Usage:
  python3 scripts/claim.py claim "<Company>" --url <posting/apply url> --role "<Role>" --runner mac|cloud
      exit 0 + prints "CLAIMED <id>"  -> you hold the company; apply now
      exit 1 + prints "BLOCKED ..."   -> someone already applied/claimed it; skip
      exit 2 + prints "ERROR ..."     -> could not sync with GitHub; do NOT apply, skip this role for now
  python3 scripts/claim.py release <id> --status applied|abandoned [--slug <company folder>]
      applied   -> claim stays (permanent record)
      abandoned -> claim file removed (company can be tried again later)

Why it is safe: GitHub accepts a push only if it is based on the latest remote state. A claim is only
granted after (1) a guard check against the freshly pulled state and (2) a successful push of the claim.
If another run pushed a claim first, our push is rejected, we pull, re-check, see their claim, and back off.
"""
import json, os, subprocess, sys, time, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAIMS = os.path.join(ROOT, "automation", "claims")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def sync():
    r = git("pull", "--rebase", "--autostash", "-q")
    if r.returncode != 0:
        git("rebase", "--abort")
        return False
    return True


def guard(company, url, exclude=None):
    cmd = [sys.executable, os.path.join(ROOT, "scripts", "company_guard.py"), "check", company]
    if url:
        cmd += ["--url", url]
    if exclude:
        cmd += ["--exclude-claim", exclude]
    cmd += ["--ignore-queue"]  # queued roles are exactly what we're about to apply to
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def commit_and_push(paths, msg):
    git("add", "--", *paths)
    git("commit", "-q", "-m", msg, "--", *paths)
    for _ in range(5):
        if git("push", "-q").returncode == 0:
            return True
        if not sync():
            return False
    return False


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def claim():
    company = sys.argv[2]
    url, role, runner = arg("--url"), arg("--role", ""), arg("--runner", "unknown")
    if os.environ.get("CLAIM_TEST_SKIP_FIRST_SYNC") != "1" and not sync():  # test hook: simulates a stale checkout
        print("ERROR: could not pull from GitHub; not claiming"); return 2
    code, out = guard(company, url)
    if code != 0:
        print("BLOCKED:", out); return 1
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from company_guard import norm
    cid = f"{norm(company) or 'x'}-{runner}-{int(time.time())}"
    os.makedirs(CLAIMS, exist_ok=True)
    path = os.path.join(CLAIMS, cid + ".json")
    json.dump({"id": cid, "company": company, "role": role, "url": url, "runner": runner, "status": "claimed",
               "claimed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
               "claimed_at_epoch": int(time.time())}, open(path, "w"), indent=1)
    git("add", "--", path)
    git("commit", "-q", "-m", f"claim: {company} ({runner})", "--", path)
    for _ in range(5):
        if git("push", "-q").returncode == 0:
            print("CLAIMED", cid); return 0
        if not sync():
            print("ERROR: rebase failed while claiming; not applying"); return 2
        code, out = guard(company, url, exclude=cid)
        if code != 0:
            os.remove(path)
            commit_and_push([path], f"unclaim: {company} ({runner}) lost race")
            print("BLOCKED (lost race):", out); return 1
    print("ERROR: could not push claim after retries; not applying"); return 2


def release():
    cid, status = sys.argv[2], arg("--status", "applied")
    path = os.path.join(CLAIMS, cid + ".json")
    sync()
    if not os.path.exists(path):
        print("no such claim", cid); return 1
    if status == "abandoned":
        os.remove(path)
    else:
        c = json.load(open(path)); c["status"] = status
        json.dump(c, open(path, "w"), indent=1)
    ok = commit_and_push([path], f"claim {status}: {cid}")
    print("RELEASED" if ok else "ERROR: release not pushed (claim will expire after 6h)", cid, status)
    # Warn only: refusing here would leave the claim to expire and allow a second application.
    slug = arg("--slug")
    if status == "applied" and not (slug and os.path.exists(os.path.join(ROOT, "companies", slug, "submitted", "submitted.md"))):
        print(f"WARNING: no companies/{slug or '<slug>'}/submitted/submitted.md. Run scripts/save_submission.py "
              "with the exact answers you sent now, while they are still in context.")
    return 0 if ok else 2


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "claim":
        sys.exit(claim())
    if len(sys.argv) >= 3 and sys.argv[1] == "release":
        sys.exit(release())
    print(__doc__); sys.exit(2)
