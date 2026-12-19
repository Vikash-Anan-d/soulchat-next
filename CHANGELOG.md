# Change log

## 2.0 local evaluation

* Replaced JWT storage with revocable cookie sessions, added one-time recovery and required adult self-attestation. Existing bearer clients must migrate.
* Introduced Alembic initialization, PostgreSQL support and explicit SQLite foreign keys.
* Added local calendar handling, editable check-ins, separate journal consent controls for keyword use, partial and weekly summaries, saved plans and offline conversations.
* Added gated discovery, relationships, group discussions, private messaging, reports and operator suspension.
* Rebuilt the browser experience, added screenshot generation, two-engine tests and container verification.

## Input snapshot

The original implementation and baseline results are recorded in [the audit](docs/AUDIT.md).
