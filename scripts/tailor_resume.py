"""Create companies/<slug>/resume.md from resume/master.md and render the PDF.

Usage: tailor_resume.py <slug> --title "..." --where "..." --summary "..." [--scale 0.97]
  --where   replaces the resume.where_default text from config.json on the contact line,
            e.g. "Berlin, Germany (hybrid, no relocation needed)"
  --summary replaces the Summary paragraph (2 sentences, ends with proof numbers)
Bullets come from the master unchanged; edit companies/<slug>/resume.md afterwards to
reorder or drop bullets for the role, then re-render with scripts/render_resume.py.
"""
import argparse
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from config import RESUME_FILENAME, WHERE_DEFAULT  # noqa: E402
p = argparse.ArgumentParser()
p.add_argument("slug")
p.add_argument("--title")
p.add_argument("--where")
p.add_argument("--summary")
p.add_argument("--scale", default="1.0")
a = p.parse_args()

text = (ROOT / "resume/master.md").read_text()
if a.title:
    text = re.sub(r"^title: .*$", "title: " + a.title, text, count=1, flags=re.M)
if a.where:
    if WHERE_DEFAULT not in text:
        sys.exit(f"resume/master.md does not contain the where_default text from config.json: {WHERE_DEFAULT!r}")
    text = text.replace(WHERE_DEFAULT, a.where, 1)
if a.summary:
    text = re.sub(r"(## Summary\n).*?\n", lambda m: m.group(1) + a.summary + "\n", text, count=1, flags=re.S)
d = ROOT / "companies" / a.slug
d.mkdir(parents=True, exist_ok=True)
(d / "resume.md").write_text(text)
subprocess.run([sys.executable, str(ROOT / "scripts/render_resume.py"), str(d / "resume.md"),
                str(d / RESUME_FILENAME), a.scale], check=True)
print("ok", d / RESUME_FILENAME)
