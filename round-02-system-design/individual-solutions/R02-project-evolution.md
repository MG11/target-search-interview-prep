# R02. Explain an existing architecture and evolve it safely

> **PUBLIC CANDIDATE REPORT; Medium.** [R2-A](https://leetcode.com/discuss/post/6780233/target-interview-experience-by-anonymous-r45a/)
> SSE, explicit Round 2 HLD, published 25 May 2025; [R2-F](https://leetcode.com/discuss/post/5726972/target-sr-engineer-bangalore-by-anonymou-qcts/)
> Senior, Bengaluru, explicit one-hour R2 HLD, published 2 September 2024;
> [R2-C](https://leetcode.com/discuss/post/5176997/target-l5-offer-bengaluru-by-anonymous_u-4jxx/)
> Senior/L5 Bengaluru, technical R2 published 19 May 2024. Interview/date asked
> unknown for all; team unknown. Rendered originals inspected by coordinating
> researcher 7 December 2026. These are separate reports of a format, not proof
> of this Lead Search round. The worked system below is **hypothetical**, not
> candidate experience. Exact duration is known only for R2-F.

**60-minute route:** 0-5 real project and ownership; 5-12 scale; 12-20 contracts/
storage; 20-35 before/after flows; 35-48 new requirement/failures; 48-55 rollout/
stakeholders; 55-60 follow-ups/closing. Replace hypothetical facts with verified
personal facts before speaking; do not claim this implementation as yours.

## 1. Clarifying questions

Which real project can be discussed without confidential details? What did you
personally own, versus the team? What business goal, baseline bottleneck,
constraints, workload and measured outcome can you substantiate? Which new
requirement is being introduced?

For a complete worked answer, assume an existing SQL-backed catalog read service
must gain text search without pausing writes. Baseline structured lookups remain.
No personal metrics, achievements or employer architecture are invented.

## 2. Functional requirements

Preserve current create/update/read contracts and ownership. Add keyword search,
filters and incremental indexing. Support explicit failures, status/freshness,
compatible rollout and rollback. Explain current limitations before proposing
new technology. Preserve existing client behavior unless a versioned contract
change is agreed.

The answer format is a requirement in its own right: tell a coherent real
before/decision/after story, then defend the proposed evolution.

## 3. Nonfunctional requirements and SLOs

Hypothetical targets: existing key read p99 <100 ms, search p99 <200 ms, ordinary
index freshness 99% within 60 seconds, 99.9% read availability. SQL acceptance
continues to mean durable authoritative state, not immediate search visibility.
No stale write overwrites, lost committed changes or authorization regressions.

Ask for actual baseline and measurement window; do not turn these practice
targets into a claimed production improvement.

## 4. Capacity estimates with explicit calculations

Assume 2M products x 4 KB = 8 GB source payload; 2.5 index expansion => 20 GB
primary derived data; one replica => 40 GB. Old plus new generation => 80 GB
before overhead. At 500 mutations/s x 2 KB, log payload is 1 MB/s or 86.4 GB/day.
2k search QPS x 10 KB = 20 MB/s response traffic.

At 2k/s and assumed 50 ms mean service time, mean concurrency is 100; this is not
a p99 claim. Snapshot 2M rows / 5k rows/s = 400 seconds ideal scan time, excluding
capture, enrichment, catch-up and validation. Compare incremental query/index
cost with tuning SQL first; small workload may not justify a separate engine.

## 5. Entities, invariants, state machines, and data model

`Product(id, owner, revision, fields, deleted)`, `Outbox(event_id, product_id,
revision, payload)`, `Idempotency(principal, operation, key, hash, response)`,
`Projection(id, revision, generation, visible_fields)`.
Unique `(product_id, revision)` outbox; scoped unique idempotency key.

Invariants: authority owns version; write/outbox commit together; derived versions
never regress; deletes survive replay; reads enforce current access policy.
Migration state: `DISCOVER -> SHADOW -> CANARY -> ACTIVE -> RETIRED`, failure
returns routing to compatible current old path.

**Worked example:** client update v12 commits but response is lost. Scoped
same-key retry returns stored v12 response; outbox relay duplicates v12; index
accepts it once logically. A delayed snapshot v10 cannot overwrite v12.
Adding search has not changed authoritative write semantics.

## 6. API design and contracts

Existing `PATCH /products/{id}` uses authenticated owner, If-Match revision and
scoped Idempotency-Key. Return committed version/ETag; stale If-Match is 412,
same key/different payload 409. Validate first, use a transaction for mutation,
recorded response and outbox.

Add `GET /search?q=...&market=...&cursor=...`; bounded inputs/page, generation-bound
cursor, explicit mode/freshness. Mandatory dependency failure 503, not empty data.
Read-your-write can use authoritative GET by ID or a documented minimum-version
read that waits only within a bounded deadline. Do not guarantee instant search
visibility after a SQL commit.

## 7. Database choices, schemas, constraints, and indexes

Keep PostgreSQL authority and existing indexes, inspect plans/selectivity/lock
waits before replacing anything. Isolation level follows invariant: row version
CAS/unique constraints for single-resource writes; multi-row invariants may need
consistent lock ordering or serializable transactions with retry.

Repeatable read is not automatically “no write skew” across databases/operators;
explain the actual anomaly. Serializable retry reruns local transaction logic,
not an already ambiguous external side effect. Search engine is a derived read
model; SQL-versus-NoSQL is about access patterns, transactions, evolution and
operations, not “SQL cannot scale.”

Outbox and idempotency records are in the same authority transaction.
Versioned index mappings separate full text and exact filters. Redis caches
only contract-safe reads, never replaces uniqueness or owner checks.

## 8. High-level architecture diagram

![Hypothetical project evolution architecture](../diagrams/project-architecture.svg)

This is a neutral worked example. Draw the actual existing system first in an
interview; label newly proposed components and personal ownership boundaries.

## 9. Explanation of every component

Client/auth preserves identity; existing service owns validation and contracts;
SQL provides durable authority; outbox makes projection intent atomic; Kafka
decouples processing and retains replay; projector applies source versions;
derived index serves new access patterns; query API enforces policy/deadlines;
control plane owns staged rollout; observability compares baseline/canary.

JVM discussion: separate blocking client executors and connection pools, expose
queue waits/GC, propagate tracing/context explicitly and close resources on
shutdown. Kotlin coroutines do not remove downstream concurrency limits.
Exception handling maps typed expected failures to contracts, logs redacted
unexpected failures once with correlation and never converts all exceptions
into successful defaults.

## 10. Critical request sequence diagram

![Authority transaction and eventual projection sequence](../diagrams/project-sequence.svg)

Mutation authenticates, checks completed idempotency result, conditionally changes
SQL state and records outbox/response atomically. Commit then return. Relay may
duplicate; projector applies only newer versions and acknowledges durable
outcomes before contiguous offset progress. Query projection separately.

Evolution: prove snapshot/CDC boundary -> backfill -> catch up -> reconcile ->
shadow compare semantic results -> canary by stable cohort -> CAS routing switch.
Keep old projection current through rollback. Mirror read traffic must not send
extra mutations or leak personal queries.

## 11. Scaling, partitioning, hot keys, and regional strategy

Start with query/index tuning and read scaling; shard only when measured limits
justify operational complexity. Partition events by stable entity; query shards
by relevant routing while bounding fan-out. A hot product is not fixed by adding
consumers to the same serialized key.

One fenced write owner; regional reads can lag under declared policy. Cross-region
active-active changes identity/version/uniqueness semantics and is not a free
availability setting. Preserve tenant isolation in routes and data placement.

## 12. Caching, queues, retries, backpressure, and DLQs

Cache key binds identity/policy where needed, product/version or query/filter,
market, cursor, generation and experiment. Fixed TTL plus invalidation and
bounded coalescing; safe stale only by policy. Redis loss invokes limited origin
fallback and load shedding.

Kafka buffer protects bursts, not unlimited overload. Bound JVM queues/pools and
use per-dependency bulkheads. Retry only classified transient operations with
jitter, budget and stable keys. Poison projection events have redacted provenance,
owner, age and controlled replay. Topic full means capacity/retention incident,
not license to commit-before-write or silently drop acknowledged authority.

## 13. Bottlenecks and failure scenarios

SQL deadlocks: consistent lock order and bounded transaction retry. External
timeout: uncertainty/idempotency/reconciliation, not repeat inside a transaction.
Slow index: throttle derived work, preserve source/logs and disclose freshness.
Bad generation: revert routing to current old path. New requirement expands
privacy scope: stop rollout pending policy approval, not a “later enhancement.”

Report p99 by stage/cohort, lock waits, pool rejection, Kafka lag/age, item failures,
freshness, relevance, error budget and cost. Unit/invariant tests, provider/HTTP
contracts, transaction/concurrency integration, shadow replay, skewed load,
timeout/restore and canary tests are proposed. Do not claim unrun production tests.

## 14. Replication, consistency, availability, and recovery

Distinguish authority commits from eventual projection reads. CAP choices are per
operation during partitions: reject unsafe writes, allow safe stale public
projection if policy permits. Quorum overlap alone is not linearizability.

Restore SQL and outbox consistently, fence old owner, reconstruct derived state
from compatible snapshot and replay, reconcile versions/deletes, then canary.
Specify accepted-write RPO separately from projection RTO. Replicas replicate
corruption; backups and restore drills are separate requirements.

## 15. Trade-offs, alternatives, and future evolution

Outbox adds a relay but prevents dual-write loss. Search adds relevance/facets and
independent scaling but creates lag/operations; SQL full text may suffice.
Migration adds temporary double storage and cross-team coordination. Define
dependency owners, canary gates and a rollback decision maker with product/SRE/
source teams. Use expand-contract schemas and backward-compatible artifacts.

**Answered follow-ups:** Why this DB? State access patterns, transactional
invariant and workload evidence, not brand preference. What would you improve?
Choose a measured bottleneck, smallest viable change and failure/rollback plan.
What did you own? Distinguish your decisions and implementation from team work;
leave missing facts blank. Kafka consumer dies? Reassignment/restoration plus
sink replay safety; stale in-flight workers remain a correctness concern.

**Truthful spoken template:** “The business problem was [verified fact]. I owned
[specific scope]. Our existing flow was [real components], with [measured
bottleneck and window]. We considered [actual alternatives] and chose [decision]
because [constraint]. For the new requirement I would preserve [invariant],
introduce [smallest change], validate with [tests/metrics], canary and retain
[rollback]. The observed result was [supported outcome], while [limitation]
remained.” Never fill these blanks with the hypothetical numbers above.
