"""Save exactly what was sent to an employer, so you can prepare for interviews later.

Usage:
  python3 scripts/save_submission.py <slug> --method form|email --url <apply url or email address> \
      --answers <answers.json> [--resume <pdf actually uploaded>] [--extra <file> ...]

  answers.json: a JSON list of {"q": "<question or field label, verbatim>", "a": "<answer exactly as entered>"}.
  For email applications, use {"q": "To"}, {"q": "Subject"} and {"q": "Body"} entries.
  --resume defaults to companies/<slug>/<resume_filename from config.json>.
  --extra copies other files that were sent (cover letter PDF etc.).

Writes companies/<slug>/submitted/: the resume PDF (+ any extras), answers.json and submitted.md
(human-readable: date, URL, resume SHA-256 and every question with its exact answer).
Run it right before clicking Submit/Send, with the values read back from the form.
"""
import datetime, hashlib, json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from config import RESUME_FILENAME  # noqa: E402


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def args_after(name):
    if name not in sys.argv:
        return []
    out = []
    for a in sys.argv[sys.argv.index(name) + 1:]:
        if a.startswith("--"):
            break
        out.append(a)
    return out


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("--"):
        print(__doc__); return 2
    slug = sys.argv[1]
    method, url, answers_path = arg("--method"), arg("--url"), arg("--answers")
    if not (method and url and answers_path):
        print(__doc__); return 2
    folder = os.path.join(ROOT, "companies", slug)
    resume = arg("--resume", os.path.join(folder, RESUME_FILENAME))
    if not os.path.exists(resume):
        print("ERROR: resume not found:", resume); return 1
    answers = json.load(open(answers_path))
    if not isinstance(answers, list) or not all(isinstance(x, dict) and "q" in x and "a" in x for x in answers):
        print('ERROR: answers must be a JSON list of {"q": ..., "a": ...}'); return 1

    out = os.path.join(folder, "submitted")
    os.makedirs(out, exist_ok=True)
    resume_copy = os.path.join(out, os.path.basename(resume))
    if os.path.abspath(resume) != os.path.abspath(resume_copy):
        shutil.copy2(resume, resume_copy)
    extras = []
    for f in args_after("--extra"):
        dst = os.path.join(out, os.path.basename(f))
        if os.path.abspath(f) != os.path.abspath(dst):
            shutil.copy2(f, dst)
        extras.append((os.path.basename(f), sha256(dst)))
    json.dump(answers, open(os.path.join(out, "answers.json"), "w"), indent=1, ensure_ascii=False)

    now = datetime.datetime.now().astimezone().isoformat(timespec="minutes")
    lines = [f"# Submitted application: {slug}", "",
             f"- Date: {now}", f"- Method: {method}", f"- Sent to: {url}",
             f"- Resume: `{os.path.basename(resume)}` (sha256 `{sha256(resume_copy)}`)"]
    lines += [f"- Also sent: `{n}` (sha256 `{h}`)" for n, h in extras]
    lines += ["", "## Questions and answers (verbatim)", ""]
    for x in answers:
        lines += [f"### {x['q']}", "", str(x["a"]).strip() or "_(empty)_", ""]
    open(os.path.join(out, "submitted.md"), "w").write("\n".join(lines))
    print("SAVED", os.path.relpath(out, ROOT), f"({len(answers)} answers)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
