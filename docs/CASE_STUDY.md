# Case study — keeping reflection separate from discovery

## The engineering question

How can a short personal diary help someone notice patterns while still allowing them to meet people without revealing what they wrote?

The starting application kept a mood note and offered five seeded groups. A single Boolean controlled both check-ins and group access. Its four passing tests confirmed a small set of happy paths. They did not exercise account reuse, authorization across users or calendar boundaries.

## Decisions

A single FastAPI process serves the browser and API. That keeps a solo deployment small and makes same-origin cookies practical. The tradeoff is that process-local quotas cannot coordinate multiple replicas. Session records make logout enforceable and keep deleted accounts from being reachable through an old ID-bearing token.

The data model uses unique user/date entries instead of an onboarding step counter. A five-day summary can be recomputed after a deletion. For example, reports of energy 2, 4 and 3 yield a mean of 3 and a change of +1. The reflection stays partial. A user can backfill dates, so the product cannot infer sustained usage or a personality type.

Matching has its own inputs. If two people select books and English in the same categories, those two shared values explain their ranking. A private note about loneliness adds no points. Membership, contact and discovery each have separate checks. A block overrides an accepted request. Direct messages are polled to keep the first implementation deployable without a message broker.

A rule-based guide keeps evaluation independent of API credentials and network calls. Its narrow vocabulary and inability to assess safety are real limitations. A provider protocol leaves room for a future consented integration.

## Verification and tradeoffs

The revised suite passed against SQLite and PostgreSQL 17. A mobile walkthrough exposed ambiguous navigation and clipped links. An expandable menu and corrected accessible name passed the repeated Chrome walkthrough. The production-mode image served its static assets and readiness endpoint against PostgreSQL. See [results](IMPLEMENTATION.md) for scope. No real-user effectiveness, scale or reliability study was performed.
