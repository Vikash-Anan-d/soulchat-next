# Reproducing verification

Use the activated Python 3.13 environment from README.

```sh
python -m pytest -q
ruff check app tests migrations
ruff format --check app tests migrations
python -m playwright install chromium
python tests/browser.py
pip-audit -r requirements.txt --no-deps --disable-pip
docker build -t soulchat:local .
```

On Windows with installed Chrome, set `$env:BROWSER_CHANNEL='chrome'` instead of downloading Chromium. The browser script runs a private test Uvicorn server, migrates disposable SQLite storage and overwrites docs/landing.png, insights.png, dashboard.png, journal.png and mobile.png inside docs. It checks registration validation, sign-in, preferences, five dated entries, insights, journal text escaping, chat, discussion posting and logout. It runs axe in five states and checks document width at desktop, tablet and phone sizes. It is a browser integration test, not isolated component coverage or a full manual WCAG assessment.

The API suite uses temporary SQLite by default. Set SOUL_TEST_URL only to an empty disposable PostgreSQL database using the postgresql+psycopg driver. It refuses a database with existing tables and clears test data between tests. See the CI workflow for a disposable service. The suite covers login failures, session expiry, rotation, logout, consent, boundaries, uniqueness, malicious-looking text, access isolation, safety routing, shared interests, rejection, blocking, membership, reactions, messages, moderation and deletion.

Manual release checks still include keyboard and screen reader testing, additional browsers, concurrent account changes, proxy configuration, realistic load, restore drills and independent security review. Keep any failures in the report. Do not publish real user data in screenshots.
