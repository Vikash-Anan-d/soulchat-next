# SoulChat Next

[Live demo](https://soulchat-production-1433aab9.up.railway.app/) · [Engineering case study](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/docs/CASE_STUDY.md) · [Architecture](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/ARCHITECTURE.md) · [API reference](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/API.md)

SoulChat Next is a self-hostable wellness journal for adults. Record how you feel, compare five check-ins and choose a small activity for the week ahead. If you explore communities, your selected interests guide the suggestions. Your journal stays out of the matching algorithm.

![SoulChat dashboard showing five recorded dates, recent mood and energy entries, and a reflection prompt](https://raw.githubusercontent.com/Vikash-Anan-d/soulchat-next/main/docs/dashboard.png)

## Try the live demo

The Railway deployment runs FastAPI and PostgreSQL. **Private reflection and community browsing are enabled. Public social interactions are disabled** while moderation and abuse-response procedures are developed.

Use fictional entries for this demo. The app is for adults aged 18 and over. It cannot diagnose a condition, provide treatment or respond to emergencies.

1. **Create an account.** Choose a password of at least 12 characters. Save the one-time recovery code in a password manager. There is no email reset.
2. **Choose what to share.** Confirm your time zone, add an interest such as music and opt into private storage. Journal keyword counts and chat access to your latest mood have separate switches.
3. **Try five dates.** Use five different calendar dates, including past dates if you like. Open Insights after the first entry and again after the fifth. Edit or delete a check-in to see the calculations change.
4. **Explore a next step.** Edit an activity suggestion, write in the journal or ask the rule-based guide for a reflection prompt.
5. **Clean up.** Open Privacy to download your JSON export or delete the demo account.

[Landing page](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/docs/landing.png) · [Five-day insights](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/docs/insights.png) · [Tablet journal](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/docs/journal.png) · [Mobile chat in dark mode](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/docs/mobile.png)

## What works where

| Capability | Live demo | Private test environment |
| --- | --- | --- |
| Registration, sign-in and recovery codes | Enabled | Enabled |
| Daily check-ins, journal, insights and activity planning | Opt-in | Opt-in |
| Offline guide with saved conversations | Opt-in | Opt-in |
| Curated community directory | Enabled | Enabled |
| JSON export and account deletion | Enabled | Enabled |
| SoulMatch, friend requests and connections | Disabled | Available with the social flag |
| Community creation, membership, posts, replies and reactions | Disabled | Available with the social flag |
| Direct messages, notifications, blocking and reporting | Disabled | Available with the social flag |

## How the five-day summary works

A database constraint allows one check-in per account per local date. The server checks dates against the user's IANA time zone. The latest five eligible dates count even when there are gaps. Backfilled dates count, so the summary measures entries across dates rather than daily visits.

For example, suppose someone records the following five check-ins.

| Check-in | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| Mood | Okay | Good | Low | Great | Good |
| Energy out of 5 | 3 | 4 | 2 | 5 | 4 |

The summary reports **3.6/5 average energy**, a **one-point increase** from first to last and two entries marked *Good*. A separate seven-day view includes today and the preceding six calendar days. With fewer than five dates, the app labels the reflection as partial.

Activity counts show which moods occurred alongside a named activity. They cannot establish what caused a change. The planner explains its suggestions using selected interests, goals and recent reports. Users can edit, complete or dismiss each idea.

## Engineering decisions

| Layer | Implementation | Why it matters |
| --- | --- | --- |
| Browser | HTML, CSS and JavaScript served by FastAPI | One origin, responsive layouts, dark mode and no frontend build step |
| API | Python 3.13, FastAPI and Pydantic | Request validation and interactive API documentation in development |
| Persistence | SQLAlchemy Core, Alembic, SQLite and PostgreSQL | Lightweight local setup and a migration path for fresh deployments |
| Authentication | Argon2id and server-side sessions | Logout and password recovery can revoke existing sessions |
| Assistant | Deterministic Python rules behind a provider interface | Reproducible prompts without external AI credentials |
| Delivery | Docker, Compose, GitHub Actions and Railway | Repeatable builds with separate liveness and database readiness checks |

### Assistant and privacy

“Offline” means the guide runs on the SoulChat server without calling an external language model. The hosted demo still requires an internet connection. The guide selects English prompts using rules and can incorporate the latest mood only when permitted. Its keyword-based distress response can miss urgent language.

The browser receives an HttpOnly, SameSite Strict cookie. Production adds the Secure flag. Sessions expire after eight hours. Writes require a custom header, and the server checks the browser origin when present.

Withdrawing private storage deletes check-ins, journal entries, saved plans and assistant conversations. Social records have separate controls. Database operators can read stored content. The application does not provide end-to-end encryption. See [Privacy](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/PRIVACY.md) and [Security](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/SECURITY.md) before using real data.

### SoulMatch and messaging

When social features are enabled, discovery requires both people to opt in. Each exact shared category and value adds one point. Two people who select *books* under interests and *English* under languages share two matches. The interface shows those overlaps. Mood histories, assistant conversations and journal text never contribute to the score.

Only accepted connections can exchange direct messages. An open conversation polls every six seconds while visible. Blocking removes the connection and prevents further requests. Operators can review reports and suspend accounts through a command-line tool.

## Run locally

Use Python 3.13 and a fresh database. The initial migration stops if it encounters the original unversioned schema. Preserve any existing database and read the [migration guide](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/DEPLOYMENT.md) first.

~~~sh
git clone https://github.com/Vikash-Anan-d/soulchat-next.git
cd soulchat-next
~~~

**Windows PowerShell**

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
~~~

**macOS or Linux**

~~~sh
python3.13 -m venv .venv
source .venv/bin/activate
~~~

**Install, migrate and start** in the activated environment.

~~~sh
python -m pip install -r requirements-dev.txt
python -m alembic upgrade head
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
~~~

Open [the app](http://127.0.0.1:8000), [Swagger UI](http://127.0.0.1:8000/docs) or [the readiness endpoint](http://127.0.0.1:8000/api/ready). The default SQLite database is `./soulchat.db`. For a runtime-only installation, use `requirements.txt`.

### Configuration

The Python service reads process environment variables. It does not automatically load `.env`. Docker Compose reads its own environment settings.

| Variable | Purpose |
| --- | --- |
| `APP_ENV` | Set to `production` for secure cookies and production configuration checks |
| `DATABASE_URL` | Defaults to SQLite locally. Production requires a `postgresql+psycopg://` URL |
| `ORIGIN` | Exact public HTTPS origin without a trailing slash in production |
| `SOCIAL_ENABLED` | Defaults to off. Set to `1` only for controlled social testing |
| `DB_PASSWORD` | Local Compose database password. Keep it outside version control |

For a private social walkthrough, stop the local server, set `$env:SOCIAL_ENABLED='1'` in PowerShell or `export SOCIAL_ENABLED=1` in Bash, then restart Uvicorn. Use two browser profiles and two synthetic accounts. Choose a shared interest, enable discovery, accept a request, send a message and test blocking. Return the flag to `0` and restart when finished.

## Test and build

Run these commands from the activated development environment.

~~~sh
python -m pytest -q
ruff check app tests migrations
ruff format --check app tests migrations
python -m playwright install chromium
python tests/browser.py
pip-audit -r requirements.txt --no-deps --disable-pip
docker build -t soulchat:local .
~~~

The browser walkthrough starts a disposable server and regenerates the screenshots under `docs/`. The API suite uses temporary SQLite by default. Set `SOUL_TEST_URL` only to an **empty, disposable PostgreSQL database**. The suite clears test data between cases.

### Verification record

The same 12 API tests passed locally on SQLite and PostgreSQL 17. The local Chrome walkthrough, Docker build and runtime dependency audit also passed. A live smoke test verified registration, login, five-date insights, an offline chat response and deletion of the synthetic account.

The [first GitHub Actions run](https://github.com/Vikash-Anan-d/soulchat-next/actions/runs/50487951404) passed both database test steps and timed out waiting for a browser chat reply. That run skipped the dependency audit and Docker build. See [current workflow results](https://github.com/Vikash-Anan-d/soulchat-next/actions) for subsequent runs.

## Deployment and next steps

The Railway demo was deployed from [commit a443ede](https://github.com/Vikash-Anan-d/soulchat-next/commit/a443eded627f37d83d5261beee0b404dfd03f136) with PostgreSQL, a pre-deployment Alembic migration and `/api/ready` as the health check. The deployment is pinned to that commit. Publishing a new GitHub commit does not automatically update this instance.

Before opening social features to the public, priorities include staffed moderation, stronger age and email verification, shared rate limits, backup restoration drills and independent privacy and security review. The current age gate relies on self-attestation.

| Guide | Contents |
| --- | --- |
| [Architecture](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/ARCHITECTURE.md) and [API](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/API.md) | Data model, transactions, endpoints and access rules |
| [Testing](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/TESTING.md) and [implementation report](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/docs/IMPLEMENTATION.md) | Local evaluation, browser checks and limitations |
| [Deployment](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/DEPLOYMENT.md) | Docker Compose, environment settings, migrations, backup and restore |
| [Case study](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/docs/CASE_STUDY.md) and [original audit](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/docs/AUDIT.md) | Starting point, design decisions and tradeoffs |
| [Roadmap](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/ROADMAP.md) and [contributing](https://github.com/Vikash-Anan-d/soulchat-next/blob/main/CONTRIBUTING.md) | Remaining work and development workflow |
