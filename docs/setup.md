# Setup by hand

`/setup` inside Claude Code walks through all of this. Use this page if you want to do it yourself or see what the command does.

## 1. Your own private repo

Create your repo from this template and keep it private. It will hold your tracker, every resume and every essay the bot sends. The duplicate guard also depends on it: `scripts/claim.py` pushes a claim file to `main` before each submission, so the Mac needs push access. Check with:

```bash
gh auth status
git push --dry-run
```

## 2. Python

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Only `reportlab` is needed, for the PDF. The scanners use `curl`.

## 3. Your files

1. `config.json`. Set `candidate.name` and `candidate.resume_filename`. Rewrite `search.loc_ok` for your cities and countries. Adjust `search.title_ok` and `search.title_no` for your field. Pick `search.feeds` from swissdevjobs, arbeitnow, himalayas, jobicy, remoteok, remotive, workingnomads, hn.
2. `work-history.md`. Write everything down, with numbers. The bot refuses to claim what is not here, so a thin file gives thin applications.
3. `resume/master.md`. Keep the markdown conventions listed at the top of `scripts/render_resume.py`. The last part of the second `contact:` line must equal `resume.where_default` in `config.json`, because `tailor_resume.py --where` replaces that text for each role.
4. `automation/preferences.md`. Location, role types, cap per run, salary, resume rules, voice.
5. `cp automation/profile.example.md automation/profile.local.md` and fill it in. It is gitignored.
6. `automation/blocklist.json`. Add your current employer:
   ```json
   [{"company": "Acme Travel", "domains": ["acmetravel.com"], "reason": "current employer"}]
   ```
7. `automation/boards.json`. These are the public board slugs of the companies I watched. A slug is the part after `jobs.ashbyhq.com/`, `boards.greenhouse.io/` or `jobs.lever.co/`. Add the companies you care about.

Test it:

```bash
.venv/bin/python scripts/render_resume.py resume/master.md /tmp/master.pdf && open /tmp/master.pdf
python3 scripts/scan_feeds.py --days 7 | head -30
python3 scripts/scan_ats.py --days 7 | head -30
```

If the lists are full of roles you would never take, tighten the regexes before going further. Every bad lead costs the bot time on each run.

## 4. Phone notifications

The bot uses [ntfy.sh](https://ntfy.sh), which needs no account.

```bash
echo "jobs-$(openssl rand -hex 8)" > automation/ntfy_topic
automation/ntfy.sh default "Job bot" "Test notification"
```

Install the ntfy app on your phone and subscribe to the topic name in that file. Anyone who knows the topic can read your notifications, so keep it random and out of git. The file is gitignored.

## 5. Chrome

The Mac run drives your normal Chrome through the Claude in Chrome extension. It uses your real browser profile, which is why ATS forms and Gmail work without the bot ever handling a password.

1. Install the Claude in Chrome extension from the Chrome Web Store and sign in with the same Claude account that Claude Code uses.
2. In the extension settings, allow it to act on the sites it will need without asking each time: `mail.google.com` and the ATS domains (`jobs.ashbyhq.com`, `boards.greenhouse.io`, `job-boards.greenhouse.io`, `jobs.lever.co`, `apply.workable.com`, `jobs.smartrecruiters.com`, `*.teamtailor.com`, `*.personio.de`, `*.hibob.com`). An unattended run cannot click an approval prompt, so a site that still asks is a site the bot gets stuck on.
3. Sign in to Gmail in that Chrome profile, with the address you apply from. Email applications attach the PDF through the Gmail compose window.
4. Check the connection. Start `claude --chrome` in the repo, run `/chrome`, and ask it to open a tab and take a screenshot.
5. Leave Chrome running with at least one window open. If the extension is unreachable when a run starts, the bot does email applications only and sends a "browser unavailable" notification.

Notes from running this for a month:

- The run uses whichever Chrome window the extension is connected to. I did not use a separate Chrome profile. If you want the bot out of your main profile, create a second profile, install the extension there, sign in to Gmail there, and keep that window open.
- The bot opens its own tabs. You can keep working in other tabs while it runs, but do not close its tab mid-form.
- The Mac has to be awake at run time. `run.sh` wraps the run in `caffeinate` so it stays awake once started. A run that launchd missed during sleep fires once after wake.
- `run.sh` passes an explicit `--allowedTools` list because a headless run cannot answer permission prompts. If you add a script the runbook should call, add it to that list too.

## 6. Gmail

Two different things talk to Gmail:

- **The Gmail connector** (claude.ai → Settings → Connectors → Gmail). Claude uses it to create drafts, search threads, apply labels and reply. Both cloud routines and the Mac run need it. Connect the account you apply from.
- **Gmail in Chrome.** The Mac run opens the draft in the browser to attach the PDF and click Send. Hand-copying base64 into a draft corrupted attachments, so the browser upload is the reliable path. The cloud run has no browser, so it attaches through the connector and then verifies the SHA-256 of the attachment against the local PDF before sending.

## 7. Dry run

```bash
automation/run.sh --dry-run
tail -f automation/logs/$(date +%F)-dry-run.log
```

Or watch it live: `claude --chrome` and say "Read automation/daily-apply.md. DRY RUN for one role." Either way the bot stops at a filled form or a Gmail draft and sends nothing. Read the resume PDF in `companies/<slug>/` and the form in Chrome. Fix `preferences.md` and `work-history.md` until you would have sent that application yourself.

## 8. Schedule on the Mac

```bash
automation/schedule.sh install     # 00:15, then every 3 hours
JOBBOT_HOURS="9 14 19" automation/schedule.sh install   # or your own hours
automation/schedule.sh status
automation/schedule.sh pause
```

With a cap of 5 per run and 8 runs a day the bot can send 40 applications a day. That is a lot. Start with two or three runs a day.

## 9. Cloud routines (optional)

Cloud routines are scheduled Claude Code sessions that run on Anthropic's servers, so they work while your Mac is closed. Create them with `/schedule` in Claude Code or at claude.ai/code. The prompts are in `automation/cloud/`. Replace every `{{PLACEHOLDER}}` first. Keep the filled copies as `*.local.md` in that folder, which git ignores.

**Job Application Inbox.** This one is worth having even if you apply by hand.

- Prompt: `automation/cloud/inbox-routine.md`
- Schedule: `7 6-20/2 * * *` (every 2 hours from 06:07 to 20:07 UTC)
- Repo: none
- Connector: Gmail
- Tools: WebSearch, Bash, Read, Write, and the Gmail tools search_threads, get_thread, get_message, reply, send_message, create_draft, list_labels, create_label, label_thread, unlabel_thread

It files receipts and rejections under `Job Search/...` labels, answers simple factual questions in the thread, and notifies you for interviews, assessments, offers and anything odd. It never books a time.

**Daily Job Applications (email).** The cloud half of the applying.

- Prompt: `automation/cloud/apply-routine.md`
- Schedule: `23 */3 * * *`
- Repo: your private repo, with permission to push to `main`
- Connector: Gmail
- Tools: WebSearch, WebFetch, Bash, Read, Write, Edit, Glob, Grep, and the Gmail tools search_threads, get_thread, get_message, create_draft, list_drafts, get_draft, delete_draft, send_message

It has no browser. It applies where the posting gives an email address and puts form-only roles into `automation/form-queue.json` with the resume already written. The next Mac run works through that queue first.

Two things to check in the routine's environment. Its network policy must allow the job sites, or every fetch returns EGRESS_BLOCKED and the run can only collect unverified leads. And `profile.local.md` is not in the repo, which is why the routine prompt carries a short Profile section. Put only what an email application needs in there.

## Pausing everything

```bash
automation/schedule.sh pause
```

Then disable the apply routine at claude.ai/code. Leave the inbox routine on, because replies keep arriving for weeks after you stop applying.
