# SoulChat Next

A self-hosted reflection journal for adults who want to notice patterns in their week and explore shared interests without turning their emotions into a public profile.

![Dashboard with five completed dates](docs/dashboard.png)

## Try it locally

Use Python 3.13. Start with an empty database. On Windows PowerShell, from the project directory, run

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m alembic upgrade head
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

On macOS or Linux use `python3.13 -m venv .venv` and `source .venv/bin/activate` for the first two steps. The runtime alone needs only requirements.txt. Open [SoulChat](http://127.0.0.1:8000) or [development API docs](http://127.0.0.1:8000/docs). Python reads process environment variables. It does not load .env automatically.

1. Register using a valid email format and a password of at least 12 characters. Save the single-use recovery code outside the app. Email ownership is unverified.
2. Sign in, choose your time zone and interests, then opt into private storage. Add a check-in. You can backfill real dates in the last year or use synthetic data in a disposable account.
3. Compare the latest five dates with the last seven calendar days. Edit an entry, mark an activity done or ask the offline guide for a reflection prompt.
4. Open Privacy to export your data. Withdrawing private storage permanently clears reflections and conversations with the guide.
5. Social writes are disabled by default. For a private demonstration only, set `$env:SOCIAL_ENABLED='1'` before starting Uvicorn. In separate browser profiles, opt two accounts into discovery with a shared interest. Request, accept, message and block. See [operator instructions](SECURITY.md).

## How it works

A same-origin HTML, CSS and JavaScript client calls FastAPI. Pydantic validates writes. SQLAlchemy Core tables and sessions use SQLite locally and PostgreSQL via psycopg in production. Alembic owns schema creation. Argon2id protects passwords. An opaque cookie references a revocable session. No paid service, model download, frontend build or API key is required.

Each calendar date has one row per person. A rolling window computes mood counts, energy differences and activity co-occurrences. Before five dates the same computations are labeled partial. A separate keyword counter requires consent. The assistant uses deterministic rules and can optionally read the latest mood. SoulMatch sorts by the count of exact shared preferences. Journals and check-ins never participate in matching.

[Landing](docs/landing.png) · [Insights](docs/insights.png) · [Tablet journal](docs/journal.png) · [Mobile guide](docs/mobile.png)

## Verify and build

```sh
python -m pytest -q
ruff check app tests migrations
python -m playwright install chromium
python tests/browser.py
pip-audit -r requirements.txt --no-deps --disable-pip
docker build -t soulchat:local .
```

[Testing](TESTING.md) explains screenshot reproduction and database isolation. [Deployment](DEPLOYMENT.md) covers Compose, environment variables, migrations and restore. [Architecture](ARCHITECTURE.md) and [API](API.md) cover data flow and endpoint contracts.

## Release boundaries

Suitable for local evaluation using synthetic data. Public launch needs independent review, verified identity and age safeguards, operational moderation, tested recovery and retention procedures, and jurisdiction-specific privacy work. Rule-based prompts can miss distress. This service cannot provide treatment or emergency care. Read [Privacy](PRIVACY.md), [Security](SECURITY.md), [Roadmap](ROADMAP.md), the [case study](docs/CASE_STUDY.md) and the [verification report](docs/IMPLEMENTATION.md).
