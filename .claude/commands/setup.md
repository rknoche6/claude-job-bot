---
description: Set this job bot up for a new person, from interview to first dry run
---

You are setting up this repo for the person in front of you. Read `README.md` and `docs/setup.md` first. Work through the steps in order and ask before every action that leaves this machine or schedules something. Skip steps that are already done.

1. **Check the basics.** Run `git remote -v`, `gh auth status`, `python3 --version`, `claude --version`. If `origin` still points at the template repo, stop and have them create their own private repo from the template. If `config.json` still says "Alex Example", setup has not happened yet.

2. **Collect their material.** Ask for their CV (PDF or text) and, if they have one, a LinkedIn export. Ask what else they have shipped that is not on the CV, with numbers.

3. **Interview them.** Ask in small batches, not one long form:
   - Where they want to work: cities, max commute, remote from which country, countries to exclude.
   - Role types and seniority. Titles to skip.
   - Languages and level.
   - Citizenship, work permit, sponsorship needs, notice period.
   - Salary floor or range.
   - Current employer and any other company that must never be contacted.
   - Projects that must stay off resumes, and bullets that must always be on.
   - How many applications per run and how many runs per day they are comfortable with. Recommend starting with 3 per run, twice a day.

4. **Write the files.**
   - `config.json`: name, resume filename, `where_default`, and regexes for title and location built from their answers. Choose feeds that fit their country.
   - `work-history.md`: from the CV and the interview. Mark every number you could not confirm with "(confirm)" and ask them to check it.
   - `resume/master.md`: one page, in the dialect documented in `scripts/render_resume.py`. The second `contact:` line must end with the `where_default` text.
   - `automation/preferences.md`: their rules, replacing the example ones.
   - `automation/profile.local.md`: from `profile.example.md`. Tell them it is gitignored.
   - `automation/blocklist.json`: current employer and anything else they named.
   - `automation/boards.json`: keep the list, add board slugs of companies they name, and remove slugs for companies that could never fit their location.

5. **Test locally.** Create `.venv` and install `requirements.txt`. Render the master resume and confirm it is one page, then open it for them. Run both scanners with `--days 7` and show the first 20 leads. Tune the regexes together until most leads are plausible.

6. **Notifications.** Create `automation/ntfy_topic` with a random topic, send a test notification, and have them subscribe in the ntfy app.

7. **Chrome and Gmail.** Follow sections 5 and 6 of `docs/setup.md`. Verify that the Chrome tools respond and that Gmail is signed in with the address they apply from. Verify the Gmail connector by listing labels.

8. **Dry run.** Follow `automation/daily-apply.md` with DRY RUN for one role, in this session, so they can watch. Show them the PDF and the filled form or draft. Ask what they would change and update `preferences.md` or `work-history.md`. Repeat until they would send it.

9. **Commit and push** the customized files. Check `git status` first and confirm `profile.local.md` and `ntfy_topic` are not staged.

10. **Schedule, only with an explicit yes.** Offer `automation/schedule.sh install` with the hours they chose. Then offer the two cloud routines from `automation/cloud/`: fill the placeholders, save the filled prompts as `*.local.md`, and create the routines with the schedule skill using the settings in `docs/setup.md` section 9. Recommend the inbox routine to everyone and the cloud apply routine only once the Mac run has gone well for a few days.

Finish by telling them how to pause (`automation/schedule.sh pause`), where the logs are, and that `needs_you` entries in `automation/applications.json` are waiting for them.
