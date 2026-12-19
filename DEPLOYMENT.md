# Deployment runbook

Use the README for local Python. This application needs a Python or container host with a persistent database. A VPS, managed container service or a Python platform such as Railway or Fly.io can be evaluated for region, cost and operational support. Static hosting alone cannot run the API. No hosting account is required for local testing.

## Local Compose

With Docker running and port 8000 available, use PowerShell

```powershell
$env:DB_PASSWORD = [guid]::NewGuid().ToString('N')
docker compose config --quiet
docker compose up --build -d
docker compose ps
Invoke-RestMethod http://127.0.0.1:8000/api/ready
docker compose down
```

Retain that password securely for subsequent starts of the named volume. Do not generate a new one for an existing volume. Compose uses development cookies on loopback and a local Postgres administrator for convenience. It runs migrations before serving. The host SQLite database is separate. For native Python development the default database is ./soulchat.db.

## Release preparation

1. Build with `docker build -t soulchat:local .`. Use immutable tags in your private release workflow. The non-root image listens on 8000.
2. Set APP_ENV=production, ORIGIN to the exact HTTPS scheme and domain without a trailing slash, SOCIAL_ENABLED=0 and DATABASE_URL to a secret SQLAlchemy URL of the form `postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE?sslmode=verify-full`. Encode credentials and configure the CA trust path. Use separate least-privileged runtime and migration roles. Never put actual connection strings into the source tree.
3. Back up first. With the migration credentials in the environment run `docker run --rm -e DATABASE_URL -e ORIGIN soulchat:local alembic upgrade head` once, then switch to runtime credentials. Use a private staging network. Configure TLS termination, a host allowlist, request size limits and shared throttling. Route /api/health for liveness and /api/ready for readiness. The default image command starts Uvicorn.
4. Check cookie flags in HTTPS staging, test registration with synthetic data, export, revoke and delete. Verify restore and incident procedures and complete SECURITY.md and PRIVACY.md review before inviting anyone.

## Migration and recovery

Revision 001 initializes an empty database and seeds five communities. It explicitly stops on unversioned original users tables. No legacy database was supplied. Preserve old files and the original application separately. Do not stamp the old schema or overwrite user data. A reviewed import and renewed consents are needed before moving historical accounts. For future revisions keep the frozen snapshot unchanged, update app/schema.py, add a new Alembic revision and test upgrades on a restored clone.

For PostgreSQL configure libpq through protected service files or environment variables. Use `pg_dump -Fc -f soulchat.dump` with PGDATABASE pointing to the source. Encrypt the dump before archival. Restore into a separate empty database using `pg_restore --exit-on-error --no-owner -d soulchat_restore soulchat.dump`. Point an isolated instance at that database and verify schema revision, row counts, a synthetic login and deletion. Invalidate restored sessions and reconcile deletions made since backup before traffic. For SQLite use the SQLite .backup command or stop the service before copying the file. Never package backups. Establish and test a retention schedule, for example daily backups with a 14-day expiry subject to legal review. Roll back with a compatible image and a verified snapshot. Revision 001 refuses destructive downgrade.

## Troubleshooting

* 503 means the database or migration revision is unavailable. Check network, TLS and `python -m alembic current`.
* 403 on writes usually indicates a missing X-Soul header, origin mismatch, consent or social restriction. A Secure cookie requires HTTPS.
* 429 means the IP window is full. Check trusted proxy configuration before changing limits.
* If Docker cannot pull images check registry DNS and connectivity. If 8000 is busy, stop your local development process or change the host port.
* Logs intentionally omit request payloads and errors shown to users are generic. Monitor rates of 5xx and readiness failures and investigate with synthetic data.
