# What to apply to, and how to write

The runbook (`daily-apply.md`) tells the bot how to apply. This file tells it what you want. It is committed, so the cloud run can read it. Keep private facts (phone, address, date of birth) in `profile.local.md` instead.

When you change the location rule here, change `search.loc_ok` in `config.json` too. The scan scripts filter with that regex before the bot ever reads this file.

## Location
- In scope: on-site or hybrid roles in Berlin, plus fully remote roles that allow working from Germany.
- Out of scope, skip without writing a resume: every other city and country, unless the role is fully remote from Germany.
- Hybrid roles at out-of-range sites are skips even with only 1-2 office days.

## Role types
- Backend, ML engineer, AI/LLM engineer, data/platform engineer, founding engineer, full-stack. Mid-level.
- Skip: staff/principal/lead titles requiring 7+ years, junior and intern roles, PhD research roles, management roles, roles that require a language you do not speak fluently.
- Skip: recruiting agencies, unpaid or volunteer roles, AI-training gig platforms, contracts.

## Limits
- At most 5 applications per run.
- One application per company, ever.

## Salary
- Use the posted range if there is one. Otherwise EUR 80-90k for mid-level roles.

## Work permit
- EU citizen. No sponsorship needed in the EU.

## Resume rules
- Summary: 2 sentences, no "I", ending with the 2-3 proof numbers most relevant to the role.
- Structure: one scope bullet per job, then sub-bullets that each end in a **bold result** with a number. No bullet without an outcome.
- Always keep: (list the bullets that must stay on every resume).
- Never include: (list projects from work-history.md that must stay off resumes).

## Writing voice
- Essays and cover notes: write in the voice of the target company's founders and hiring managers. Read their public quotes, site copy and the job ad, and mirror the tone. Facts still come only from work-history.md.
- Email applications: 3 short paragraphs or 3 bullets, first person, no clichés, no em dashes.

## Standing answers
- Failure story, if a form asks for one: (point to the story in work-history.md).
- If a form says AI-written answers disqualify the application: skip it, log status "skipped", note why.

## Personal-project rule
- If a role centres on a product or skill you have not used, and a small public project would prove it: do not apply. Log status "held_project" and append the idea to `automation/project-queue.md`. Build the project, add it to work-history.md, then let the bot apply.
