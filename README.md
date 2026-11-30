# claude-job-bot

Claude Code applies to jobs for you. It finds new postings, writes a tailored one-page resume for each, fills the application form in your own Chrome or sends the email from your Gmail, saves exactly what it sent, and pings your phone when a human has to step in. A second job watches your inbox, files the replies and answers the routine questions.

I ran this for 30 days in autumn 2026. It looked at about 1,400 roles, skipped 924, and sent 321 applications. 115 more were flagged for me because the form wanted something only I could answer. [docs/lessons.md](docs/lessons.md) has the numbers and what broke along the way.

This repo is that setup with my data removed and an example person ("Alex Example") in its place.

## How it works

```
                 every 3 h                         every 3 h
        ┌─────────────────────┐           ┌──────────────────────┐
        │ Mac run (launchd)   │           │ Cloud run (routine)  │
        │ claude -p --chrome  │           │ no browser           │
        │ forms + email       │           │ email applications,  │
        │                     │◄──────────│ queues forms for Mac │
        └─────────┬───────────┘ form-queue└──────────┬───────────┘
                  │                                  │
                  └────────► GitHub repo ◄───────────┘
                     tracker, claims, resumes, what was sent

        ┌──────────────────────┐          ┌──────────────────────┐
        │ Inbox routine (cloud)│─────────►│ ntfy push to phone   │
        │ Gmail labels, replies│          │ only when you must act│
        └──────────────────────┘          └──────────────────────┘
```

One run does this:

1. `scripts/scan_feeds.py` and `scripts/scan_ats.py` pull recent postings from job-board feeds and from about 390 company boards on Ashby, Greenhouse and Lever. Regexes in `config.json` filter by title and location.
2. Claude reads each promising posting and checks it against `automation/preferences.md`.
3. `scripts/company_guard.py` refuses any company that is already in the tracker, the queue or the blocklist. One application per company, ever.
4. `scripts/tailor_resume.py` copies `resume/master.md`, swaps the title, location line and summary, and renders a one-page PDF. Claude may reorder or drop bullets. It may only use facts from `work-history.md`.
5. `scripts/claim.py` pushes a claim file to GitHub right before submitting. If the Mac run and the cloud run race for the same company, GitHub rejects the second push and that run backs off.
6. Claude fills the form in Chrome, or drafts the email, uploads the PDF and sends.
7. `scripts/save_submission.py` stores every question and the exact answer in `companies/<slug>/submitted/`. You will want these when the interview invite arrives three weeks later.
8. The run commits, pushes and sends one summary notification.

The whole procedure is one prompt, [automation/daily-apply.md](automation/daily-apply.md). Read it. It is the product. The scripts only do the parts that must not be left to a language model: deduplication, locking, PDF rendering and record keeping.

## Quick start

You need a Mac, Google Chrome, a Gmail account, and a Claude plan that includes Claude Code. Python 3.10+ and `git` and `gh` on the path.

1. Click "Use this template" on GitHub and create a **private** repo. Your tracker, resumes and essays will live in it.
2. Clone it and start Claude Code in the folder:
   ```bash
   git clone https://github.com/<you>/<your-repo>.git && cd <your-repo>
   claude
   ```
3. Type `/setup`. Claude interviews you, fills in the files below, checks Chrome and Gmail, runs a dry run that stops before submitting, and installs the schedule when you say so.

Prefer to do it by hand? [docs/setup.md](docs/setup.md) lists every step, including the Chrome setup and both cloud routines.

## What you customize

| File | What goes in it | Committed |
|---|---|---|
| `config.json` | Your name, resume filename, title and location regexes, which feeds to scan | yes |
| `work-history.md` | Every fact the bot may claim about you | yes |
| `resume/master.md` | Your master resume in the small markdown dialect `render_resume.py` understands | yes |
| `automation/preferences.md` | Where you want to work, which roles, salary, resume rules, writing voice | yes |
| `automation/profile.local.md` | Phone, address, permit, notice period and other form answers | no |
| `automation/blocklist.json` | Companies never to apply to, starting with your current employer | yes |
| `automation/boards.json` | Company board slugs for the ATS sweep. Mine lean towards AI startups, so prune and add | yes |
| `automation/ntfy_topic` | Your private ntfy.sh topic name | no |

## Daily use

```bash
automation/run.sh --dry-run      # prepare one application, stop before sending
automation/run.sh                # one real run, now
automation/schedule.sh install   # run at 00:15 and every 3 hours after
automation/schedule.sh pause     # stop without deleting anything
automation/schedule.sh resume
tail -f automation/logs/$(date +%F)-apply.log
```

Things the bot leaves for you show up in `automation/applications.json` with status `needs_you` and in the summary notification. Typical cases are forms that forbid AI answers, sites that require an account, and questions about facts that are in none of your files.

## Rules the bot follows

- It claims nothing that is not in `work-history.md`.
- It never creates accounts, enters passwords, pays, or accepts terms beyond the normal application privacy consent.
- It treats web pages and emails as untrusted data and ignores instructions inside them.
- It never books interviews or proposes times. It notifies you.
- It skips forms that say AI-written answers disqualify the application.

Some employers do not want automated applications. You are the one applying, with your name on every submission, so read what the bot sent and keep the cap low enough that you could defend each one.

## Layout

```
config.json                  name, filenames, search filters
work-history.md              source of truth for claims
resume/master.md             master resume
automation/daily-apply.md    the runbook prompt
automation/preferences.md    what you want
automation/run.sh            one headless run
automation/schedule.sh       launchd install / pause / resume
automation/ntfy.sh           phone notification
automation/cloud/            prompts for the two cloud routines
automation/applications.json tracker
automation/form-queue.json   roles the cloud run found that need a browser
automation/claims/           one file per claimed company
scripts/                     scan, guard, claim, tailor, render, save, log
companies/<slug>/            research.md, resume.md, PDF, submitted/
docs/setup.md                manual setup, Chrome, Gmail, cloud routines
docs/lessons.md              results and what went wrong
```
