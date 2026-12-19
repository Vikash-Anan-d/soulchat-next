# Design and data flow

The service is a modular monolith. A single origin avoids cross-origin credentials. The static client uses fragment routing and keeps only a theme preference in local storage. Each page refreshes identity through /api/me. On a mutation the browser sends a custom header, waits for the result and reloads authoritative state. The build copies static files unchanged.

| Module | Responsibility |
| --- | --- |
| app/main.py | Routing, response headers, error redaction, throttling, liveness and readiness |
| app/core.py | Engine, request session, user lookup, calendar and tag helpers |
| app/account.py | Auth, recovery, consent, preferences, export, deletion |
| app/reflection.py | Daily entries, journal, arithmetic, plans and offline provider |
| app/social.py | Discovery, relationships, community discussions, alerts and messages |
| app/moderate.py | Direct database operator workflow |
| app/schema.py | Current relational model |

## Persistence

Users own sessions, tags, checkins, journal, plans and threads. Threads own turns. Account flags hold current consent. Interest choices live as unique user/kind/value triples. The unused original interests string is empty. Pairs store the initiator, recipient and a canonical sorted key unique across directions. Blocks are directed with bidirectional enforcement. Messages and alerts reference both participants. Community memberships and reactions enforce unique pairs. Posts use one nullable parent for a single comment level. Account dependencies cascade on deletion. See migrations/initial.py for the frozen initial DDL.

SQLAlchemy wraps writes in transactions. Current user lookup locks the account for the request on PostgreSQL. SQLite uses BEGIN IMMEDIATE on authenticated writes and enables foreign keys per connection. Database uniqueness handles simultaneous duplicate entries. Rollback occurs on session close after failures. Concurrency between different accounts has not been stress-tested.

## Algorithms

A stored date represents the local day selected at entry. Changes of IANA zone do not rewrite history. Validation allows today through 365 days earlier. The latest five nonfuture distinct dates count even across gaps. Backfilled dates count, so completion is evidence of five entries rather than five visits. The weekly window includes today and six preceding dates. Energy delta equals newest minus oldest. Activity associations count each exact trimmed lowercase activity with each mood. No causal or psychological conclusions follow. Keyword themes count each supported English word at most once per entry across the whole journal.

Activity rules use stated interests, goals, a mean energy threshold of 2.5 and at least three low or anxious reports. Feedback persists by idea title. Users can edit plans, complete or dismiss them. Separate directory recommendations rank matching topics first.

Discovery intersects normalized category/value pairs for users who both opted in. One point per shared pair, with no predicted personality score. Previously connected users remain reachable after hiding discovery. Accepted pairs can read their latest 100 messages by polling every six seconds while the conversation is visible. This avoids a broker but scales poorly. Per-user lookups and unpaginated histories suit only small deployments.

## Provider boundary

The Provider protocol accepts a text prompt, optional approved mood and previous turn. The offline implementation selects fixed responses. A safety rule runs first. No remote provider is configured or callable. Future adapters need separate transmission consent, minimal context, server-only credentials, timeout and retry budgets, validated output, quotas and redacted telemetry before activation.
