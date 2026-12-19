# Working on SoulChat

Preserve FastAPI and the same-origin static client. Use Python 3.13, the pinned dev environment and commands in TESTING.md. Before delivery run Ruff, pytest, the disposable browser script and a Docker build. Run database-sensitive tests against an empty disposable Postgres database too. Never set SOUL_TEST_URL to a user's database.

Keep user identity server-derived. Treat entries and guide history as sensitive. Do not expose them in matching, logs, test fixtures or documentation. Do not add an outbound AI call by default. Make no diagnostic claims. Keep social features disabled unless explicitly evaluated in isolation. Preserve withdrawal, deletion and authorization tests. Keep frozen migrations stable and create forward revisions. Do not publish or deploy without permission. Record real results and unresolved risks.
