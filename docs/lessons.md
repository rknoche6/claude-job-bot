# What happened when I ran it

30 September to 29 October 2026. Software roles, first worldwide, later narrowed to commuting distance from home.

## Numbers

| | |
|---|---|
| Roles evaluated and logged | about 1,400 |
| Skipped after reading the posting | 924 |
| Applications sent | 321 |
| Left for me (`needs_you`) | 115 |
| Held until I build a small project first | 19 |
| Companies on the ATS sweep list | about 390 |

Most applications went through web forms. Ashby alone was roughly a third, then Greenhouse, then plain email at about one in ten. Lever, SmartRecruiters, Workable, Teamtailor, Personio and HiBob made up the rest.

Volume was never the hard part. Five applications every three hours is more than anyone should send. If I started again I would run it twice a day with a tight location filter from day one.

## What broke, and the fix that is now in the repo

**Two runs could pick the same company.** The Mac run and the cloud run overlap, and both read the same feeds. A tracker file alone cannot stop them from applying to the same posting minutes apart. Fix: `scripts/claim.py`. A claim is a file pushed to GitHub, and GitHub only accepts a push based on the latest state, so exactly one run wins. Claims older than 6 hours that never completed count as abandoned.

**Name matching let duplicates through.** "ADG" and "Accelera Digital Group" are one company. Job boards share inbox domains. Workable URLs have no company in the path. `scripts/company_guard.py` grew a rule for each case, and matches on both the normalized name and the ATS board slug.

**The Mac fell asleep mid-run.** A 03:15 run stalled for three hours. Fix: `caffeinate -i -s` around the run, plus a hard time limit.

**Corrupted email attachments.** Early on the model copied the PDF as base64 into the draft by hand and dropped characters. Fix: on the Mac, upload the file through the Gmail compose window in Chrome. In the cloud, attach, download the attachment again and compare SHA-256 before sending.

**I could not find what I had written.** An interview came up and the tracker only had a one-line note about the essay I had submitted. Fix: `scripts/save_submission.py` runs before every Submit and stores each question with the exact answer, read back from the page.

**Setting form values with JavaScript did not stick.** React-based forms ignore `.value = ...`. The runbook now carries the per-ATS notes that worked: real keystrokes on Ashby, the native value setter on Greenhouse, shadow DOM handling on SmartRecruiters. Always read the values back before submitting.

**The cloud run could not reach job sites.** The default network policy blocked them. The runbook tells the cloud run to stop probing after two blocked fetches and collect leads through web search instead, and the Mac verifies them.

**Scope drift.** My first rules allowed several countries with visa sponsorship. A month later I only wanted roles near home, and 84 queued roles were out of scope. The location rule now lives in two places only, `automation/preferences.md` and `search.loc_ok` in `config.json`. Decide what you want before the first real run.

**Resumes that listed weak projects.** The model will use anything in `work-history.md`. The "never include" list in `preferences.md` exists because of that.

## What I would tell someone starting

- Write `work-history.md` properly. An hour there improves every application after it.
- Do several dry runs and read the output like a recruiter would.
- Keep the personal-project rule. Not applying until a small public project proves the skill beats an application that admits the gap.
- Turn on the inbox routine first. It is useful on its own and it is the low-risk half.
- Replies arrive in Gmail, and I tracked them with Gmail labels more than in `applications.json`, so the tracker undercounts responses. If you care about conversion numbers, have the inbox routine write them back to the repo.
