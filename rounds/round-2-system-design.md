# Round 2: System design / HLD

**Confirmed by you:** the upcoming round 2 is System design / HLD. Exact prompt, duration, interviewer and scoring remain unknown. The priorities below are preparation recommendations, not predicted Target questions.

## What to study first

| Priority | Material | What you should be able to explain without notes |
|---|---|---|
| P0: complete design | [Product search HLD](../01-product-search.md) | Requirements, scale, authority, API/schema, ingestion and serving, latency budget, replay/delete safety, rollout and recovery |
| P0: complete design | [Ratings/reviews HLD](../02-ratings-reviews.md) | Verified purchase, immutable revisions, moderation races, idempotency, correct aggregates, hot products, owner insights and delivery estimate |
| P1: correctness follow-ups | [Kafka delivery](../questions/T03-kafka-correctness.md), [migration](../questions/T07-search-migration.md), [CAP](../questions/T09-cap.md) | Crash-after-write replay, contiguous offsets, tombstones, snapshot/change boundary, current rollback and operation-specific partition behavior |
| P1: latency and scale | [Tail latency](../questions/T08-tail-latency.md), [Redis](../questions/T06-redis.md), [consumer lag](../questions/T05-consumer-lag.md) | Shared deadline, explicit degradation, complete cache keys, stampedes, actual bottleneck and backlog drain |
| P1: search depth | [Fundamentals](../questions/T01-search-fundamentals.md), [hybrid retrieval](../questions/T02-hybrid-search.md), [Kafka Streams](../questions/T04-kafka-streams.md) | Inverted indexes/shards, rank fusion, embedding versions, model rollout, joins/windows/late events |
| P2: alternate design | [Notification production HLD](../questions/L01-notifications.md#production-hld-walkthrough) | Durable intent, outbox, provider quotas, consent, accepted versus delivered and unknown outcomes |
| P2: supporting component | [Distributed rate-limiter HLD](../questions/M01-rate-limiter.md#distributed-hld-walkthrough) | Shared atomic admission, burst/refill, safe cleanup, failover strictness and regional quotas |
| Brief supporting revision | [Project deep dive](../questions/B01-project.md), [incident ownership](../questions/B03-incident.md), [prioritization](../questions/B06-prioritization.md) | Defend a real design decision, explain operational ownership, state dependency-conditioned estimates |

Product search is role-based synthesis; ratings/reviews is a reported Lead prompt from another candidate's first round. Neither is confirmed as your round-2 prompt. Notification and rate-limiter HLD extensions are design references: their local Python implementations do not implement distributed durability.

**Deprioritize for this round:** nine DSA problems, Java collections/Streams exercises, local machine-coding implementation and broad STAR rehearsal. They remain available in the other tracks; bring them back only if the recruiter adds those formats.

## Diagrams to rehearse

Draw each diagram yourself before reading the walkthrough. Explain the arrows, state ownership and failure boundary rather than memorizing box names.

| Practice | Detailed HLD | Critical sequence |
|---|---|---|
| Product search | [Rendered architecture](../diagrams/product-search-detailed.png) | [Serving, indexing and cutover](../diagrams/search-sequence.png) |
| Ratings/reviews | [Rendered architecture](../diagrams/ratings-reviews-detailed.png) | [Submission, moderation and aggregation](../diagrams/reviews-sequence.png) |
| Alternate: notifications | [Rendered architecture](../diagrams/notifications-detailed.png) | Walk the provider-accepts/response-lost race in the answer |
| Supporting: rate limiter | [Rendered architecture](../diagrams/rate-limiter-detailed.png) | Walk two servers racing for the final token |

All 13 diagrams and easy-to-understand explanations are indexed in the [system-design guide](../system-design-guide.md). [Text companions](../diagrams/text-diagrams.md) are for quick revision; use the rendered diagrams for architecture study.

## Your one-hour answer structure

This is a practice allocation; adapt to the actual interview length and interruptions.

| Minutes | Cover | Visible output |
|---|---|---|
| 0-5 | Clarifying questions and explicit scope | User journey, must-haves, exclusions and hard correctness boundary |
| 5-10 | Functional/non-functional requirements and scale | Assumed QPS/storage/freshness, worked calculation and bottleneck implication |
| 10-17 | Entities, APIs and storage | Authority, IDs/versions, schema/indexes, pagination and error contract |
| 17-25 | Draw HLD and explain components | Readable left-to-right data/request paths; logical components need not be separate services |
| 25-38 | Walk one request and one mutation end to end | Transaction boundaries, retries, ordering, visibility and idempotency |
| 38-48 | Scaling, caching and failures | Hot keys/shards, deadline budget, overload, dependency loss and safe degradation |
| 48-55 | Recovery, consistency, security, rollout and cost | Fenced ownership, tested recovery assumptions, canary/current rollback and observability |
| 55-60 | Trade-offs, selected follow-ups and closing | Defend alternatives and summarize the most important invariant |

Opening: “I'll clarify the user journey and correctness requirements, estimate the scale, then design the APIs, data model and architecture. I'll walk one request and one update end to end before discussing bottlenecks, failures and rollout.”

Checkpoints: “Does this scope match what you intended?” After drawing: “Would you prefer a deeper discussion of correctness, latency or scaling?” Answer the interviewer's chosen branch; do not deliver a fixed monologue.

## Four-hour focused plan

| Minutes | Task | Exit criterion |
|---|---|---|
| 60 | Product search: draw and speak the full design | Explain catalog-to-visible flow, bounded retrieval and versioned deletion |
| 60 | Ratings/reviews: draw and speak the full design | Explain edit/moderation race and duplicate/reordered contribution events |
| 35 | T03/T07/T09 correctness follow-ups | Solve crash/replay, old snapshot after delete and regional partition aloud |
| 30 | T08/T06/T05 latency/cache/lag | Give a budget, cache-loss policy and backlog-drain calculation |
| 20 | T01/T02/T04 search/streaming depth | Explain lexical/vector fusion and a concrete join/window decision |
| 20 | Notification/rate-limiter production diagrams | State one hard external-effect or distributed-ownership boundary per design |
| 15 | Weakest gaps, closing and interviewer questions | Fix two specific weaknesses; do not start a new syllabus |

Total: **240 minutes**, excluding breaks. The two 60-minute blocks are full design rehearsals; do not add another mock and pretend it fits the same four hours.

## If only two hours remain

Product search 40 minutes; ratings/reviews 40; Kafka/migration correctness 20; latency/cache 10; closing and gap repair 10. Total **120 minutes**. Read the notification/rate-limiter extensions only if they are already stronger than one of the primary designs or an alternate prompt is confirmed.

## High-value interviewer follow-ups

| Follow-up | Core answer to defend |
|---|---|
| Why not SQL for everything? | SQL can be the right MVP; justify specialized retrieval or analytical projections using the actual access patterns and scale |
| Consumer wrote successfully then crashed? | Replay the same atomic guarded effect; commit only completed offset prefixes |
| Delete followed by old backfill? | Retained authority-version tombstone rejects old state |
| How is a new index complete? | Proven snapshot/change boundary, catch-up, version/delete reconciliation, query visibility and quality/load checks |
| Vector branch times out? | Lexical-only only under the agreed contract, with truthful mode; required policy is never optional |
| Redis disappears? | Bound fallback, coalesce, shed overload; no unlimited origin flood |
| User edits while moderation runs? | Approval must match the current pending immutable content revision |
| Rating event delivered twice or reordered? | Atomically replace the last contribution using full state and a monotonic state version |
| Notification provider accepted but timed out? | Unknown outcome; supported provider lookup/deduplication contract, not blind retry |
| Redis script is atomic: is the quota globally strict? | Not necessarily across failover/regions; ownership, durability and budget allocation need explicit guarantees |
| How long would delivery take? | State MVP, existing dependencies, team capacity, risks and evidence gates before giving a conditional range |

## Final 30-minute revision

Draw search and reviews from memory for 10 minutes; explain replay/delete/moderation/aggregate races for 10; rehearse latency/failure/rollback and a two-minute closing for 5; check meeting setup and prepare two interviewer questions for 5. No DSA detour unless the format changes.

Readiness means you can explain **why** each component exists, complete one concrete flow, handle a failure without breaking the invariant, and defend a simpler alternative. This is a self-check, not an official hiring rubric.
