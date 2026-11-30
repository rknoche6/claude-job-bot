# Work history

This file is the only source of facts the bot may use in resumes, cover notes and form essays. If something is not written here, the bot will not claim it. So write down more than fits on a resume: every project, the numbers, what you did yourself versus what the team did, and what went wrong.

Replace everything below with your own history. `/setup` can draft it from your CV and LinkedIn export, but check every number yourself.

## Acme Travel GmbH, Software Engineer (Oct 2022 – present)
Promotions: Junior Software Engineer (2022), Software Engineer (2024).

### Passwordless signup
- What: verified link in booking emails that creates an account without a password.
- My part: designed the token flow, built the API and the email template change, ran the A/B test.
- Result: signup rate +5 pp over 8 weeks, about 30,000 extra accounts.
- Stack: Python, FastAPI, PostgreSQL, Kafka.

### Offer-ranking API latency
- What: p99 was 500 ms because scoring blocked the asyncio event loop.
- My part: profiled it, moved scoring to a process pool, retuned workers.
- Result: p99 500 ms to 300 ms.

## Example Labs, Working Student (Jun 2021 – Sep 2022)
- Frontend work in TypeScript and React.

## Education
- BSc Computer Science, Example University, 2018 – 2021.

## Things to leave out of resumes
- List projects you do not want mentioned, with a short reason.

## Stories for essay questions
- Failure story: what happened, what you learned, what you do differently now.
- Proudest project: which one and why.
