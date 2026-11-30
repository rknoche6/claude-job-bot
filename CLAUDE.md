# claude-job-bot

Automated job applications run by Claude Code. `README.md` explains the system and `docs/setup.md` the setup.

- If `config.json` still names "Alex Example", the repo is not set up. Suggest `/setup`.
- `automation/daily-apply.md` is the runbook for unattended runs. Follow it exactly when asked to do an application run. A request for a dry run means stop before claiming, submitting, sending, committing or pushing.
- Facts about the candidate come only from `work-history.md` and `automation/profile.local.md`. Never invent or embellish.
- Never submit an application without a `CLAIMED` id from `scripts/claim.py` in the same run.
- When the location rule changes, update both `automation/preferences.md` and `search.loc_ok` in `config.json`, and the Profile section of the cloud routine prompts.
- `automation/profile.local.md`, `automation/ntfy_topic` and `automation/cloud/*.local.md` are private. Never commit them or paste their contents into anything public.
- Scripts are plain Python with no dependencies except `reportlab` for `render_resume.py`. Run them with `python3`, or `.venv/bin/python` for rendering.
