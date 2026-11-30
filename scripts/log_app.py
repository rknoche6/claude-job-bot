"""Add or update one row in automation/applications.json.

Usage:
  python3 scripts/log_app.py "<Company>" --role "<Role>" --status applied|skipped|needs_you|held_project|rejected|...
      [--method form|email] [--url <apply url or email address>] [--slug <companies/ folder>] [--notes "..."]

A row is matched by --slug if given, otherwise by company name. This script does not check for duplicates.
scripts/claim.py is the gate for that, so only log "applied" after a successful claim and submission.
"""
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "automation", "applications.json")


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


if len(sys.argv) < 2 or sys.argv[1].startswith("--") or not arg("--status"):
    print(__doc__)
    sys.exit(2)

company, status, slug = sys.argv[1], arg("--status"), arg("--slug")
notes = arg("--notes", "")
apps = json.load(open(PATH))
today = datetime.date.today().isoformat()
row = next((a for a in apps if (slug and a.get("folder") == slug) or (not slug and a.get("company") == company)), None)
if not row:
    row = {"company": company, "role": arg("--role", ""), "method": arg("--method"), "url_or_email": arg("--url"),
           "status": None, "applied_on": None, "folder": slug, "history": [], "notes": ""}
    apps.append(row)
for key, flag in (("role", "--role"), ("method", "--method"), ("url_or_email", "--url")):
    if arg(flag):
        row[key] = arg(flag)
row["status"] = status
if status == "applied":
    row["applied_on"] = today
row["history"].append({"date": today, "event": status, "note": notes})
row["notes"] = notes
json.dump(apps, open(PATH, "w"), indent=1, ensure_ascii=False)
print("LOGGED", company, status)
