# P03. Multi-system search serving with partial degradation

> **ENGINEERING SYNTHESIS; Practice only.** Original Search Team JD practice,
> not a reported Target question. [Historical S01](../../sources.md), inspected
> 30 November 2026 and re-read by coordinator 7 December, supports the role
> requirements only. Reported date/round/location and publication not applicable.
> All capacities, SLOs and service boundaries below are explicit assumptions.

**60-minute route:** framing 0-5; estimates/contracts 5-15; components 15-25;
sequence/deadlines 25-38; failures/scaling 38-50; rollout 50-55; follow-ups 55-60.

## 1. Clarifying questions

Which systems are authoritative? Which are mandatory versus optional? Is a
partially enriched product acceptable? Can cache return stale offers? Are prices
binding? What privacy, quotas, provider costs and per-market differences apply?
How are duplicate products/variants identified?

Assume mandatory catalog/eligibility retrieval, optional vector, review summary
and offer enrichment, 200 ms end-to-end budget. Search prices are advisory.
Checkout independently revalidates price/inventory. Authorization is never an
optional enrichment.

## 2. Functional requirements

Search and retrieve catalog candidates, call optional sources concurrently,
normalize/deduplicate with provenance, rank a bounded set and return actual
coverage. Support new providers behind typed contracts without changing core
policy. Apply quotas, record provider health/cost and reject unsupported
queries. Never hide a mandatory-source outage as an empty result.

## 3. Nonfunctional requirements and SLOs

Assume 10k peak QPS, end-to-end p99 <200 ms, 99.9% mandatory-success availability,
and per-provider freshness contracts. Track full versus degraded success and
coverage separately. A response at 180 ms with stale authorization is not
successful. Every queue, waiter list, client connection pool and result list has
a bound. Deadline expiry stops response mutation even if a remote call ignores
cancellation.

## 4. Capacity estimates with explicit calculations

Assume cache hit 30% for safe public first pages: 10k x 0.7 = 7k origin queries/s.
One mandatory + three optional calls yields up to 28k calls/s on misses before
retries, not 10k. At assumed 50 ms mean branch residence, each source has 350
mean in-flight calls at 7k/s; limits depend on provider capacity, not this mean
alone. With 100 candidates x 500 bytes x 7k/s, candidate transfer is 350 MB/s
per full-size source before compression.

At 15 KB response x 10k/s, egress is 150 MB/s. A 5 MB/s provider quota cannot
serve a 350 MB/s candidate plan; reduce payload/candidate count, batch or select
providers. Cache loss raises origin load from 7k to 10k/s, a 42.9% increase.
Provision or shed that excess rather than assume cache is always healthy.

## 5. Entities, invariants, state machines, and data model

`SearchContext(request_id, principal_scope, market, locale, policy_version,
generation, absolute_deadline, experiment)`. `Candidate(canonical_id, source_id,
source_version, fields, retrieved_at)`. `SourceResult(status, candidates,
coverage, freshness, latency)` uses typed statuses OK/TIMEOUT/REJECTED/FAILED.
`Response(mode, fields_missing, results, cursor)` is immutable after assembly.

Request: `VALIDATED -> FAN_OUT -> ASSEMBLING -> RETURNED | FAILED | CANCELLED`.
Late completions cannot move RETURNED back into ASSEMBLING. Hard invariant:
mandatory policy and base retrieval succeed before any successful results;
optional failure cannot insert unauthorized items or poison full-mode cache.

**Worked example:** lexical succeeds at 70 ms with p1/p2; vectors p2/p3 time out
at 95 ms; reviews return p1 only; offers exceed budget. At 105 ms assembly
uses lexical p1/p2, review p1, missing offers/vector flags. It does not invent
“zero reviews” for p2 or claim hybrid mode. Checkout still validates any price.

## 6. API design and contracts

`GET /v1/search?q=...&market=...&cursor=...` returns bounded results,
`mode=lexical_only`, `coverage={"reviews":"partial","offers":"unavailable"}`,
freshness metadata and opaque generation-bound cursor. Missing enrichment fields
are null/absent with an agreed reason, not plausible default business values.
503 if mandatory retrieval fails; 400/422 invalid contract, 429 quota, 410 expired
snapshot. A client cannot mark mandatory policy optional via request parameters.

Adapter contract: `retrieve(context, query, max_candidates) -> SourceResult`.
Context carries remaining deadline, trusted scope and experiment. Provider
schema version, ordering, freshness, pagination and quota are explicit.

## 7. Database choices, schemas, constraints, and indexes

Do not introduce a new transactional authority in the aggregator. Catalog/search
engines own their established roles; review and offer authorities stay external.
Durable provider registry stores endpoint/config revision, capabilities, quota
and owner, with CAS for risky updates. Secrets stay in managed credential storage,
not metadata responses.

Redis holds disposable safe first-page responses and bounded coalescing state.
Cache record stores generation, policy/experiment, actual mode and fixed expiry.
Provider metering/audit is asynchronous durable telemetry, not a per-query SQL
transaction on the hot path. Cursor state either signed self-contained with
expiry or stored under a bounded PIT lifecycle.

## 8. High-level architecture diagram

![Multi-system serving architecture](../diagrams/aggregation-architecture.svg)

Catalog and optional providers are parallel branches behind isolated adapters,
not a serial chain. Normalization preserves field provenance and source versions.

## 9. Explanation of every component

Gateway validates and budgets; policy resolves required scope; Redis/coalescer
reduces repeated safe work; provider selector obeys quotas/cost/capabilities;
adapters own client timeouts, schema validation and pools; mandatory catalog
provides eligible base candidates; optional services enrich only compatible
identities; normalizer rejects malformed/contradictory data; fusion/ranker limits
work; assembler freezes response and coverage; registry owns onboarding/config;
telemetry attributes failures, quality and cost.

Java/Kotlin: use bounded provider-specific executors/connection pools for blocking
I/O; nonblocking clients still need concurrency limits. A `CompletableFuture`
timeout or coroutine cancellation may not terminate a remote operation. Carry
client-level deadlines and avoid blocking common-pool threads.

## 10. Critical request sequence diagram

![Mandatory/optional fan-out sequence](../diagrams/aggregation-sequence.svg)

Ingress/auth 20 ms, parallel retrieval/enrichment cutoff 110 ms from branch
start, assembly/rank 35 ms, response 15 ms, reserve 20 ms = 200 ms. Each adapter
gets min(provider cap, remaining budget minus cleanup). Do not serially spend
110 ms per provider.

After policy/generation resolution, check complete-key cache; on miss start
allowed branches. At cutoff require catalog, incorporate only valid compatible
optional results, dedupe canonical IDs, rank and freeze. Ignore late responses;
they may update health metrics but not the returned body/full cache.
Retry only if a measured transient read failure and remaining budget allow it.

## 11. Scaling, partitioning, hot keys, and regional strategy

Stateless gateways scale by admitted work, not only CPU. Per-provider bulkheads
and quotas protect others. Popular queries coalesce with bounded waiters; unique
query floods hit global admission. Provider selection may be cohort/cost-aware
but must preserve mandatory requirements. Relevance evaluation accounts for
missing-provider bias.

Regional instances use local derived indexes and policy services under explicit
freshness. Region evacuation preserves scope/generation compatibility. Avoid
cross-region optional requests if latency/egress outweighs value. Mandatory
authority behavior during partitions follows policy, not blind local fallback.

## 12. Caching, queues, retries, backpressure, and DLQs

Complete keys bind normalized query, every filter, principal/policy scope, market,
locale, sort/page/PIT, generation, ranking/model experiment and actual coverage
mode. Fixed TTL, invalidation, jitter and short negative TTL only after healthy
mandatory retrieval. Never cache a partial response as full hybrid.

Synchronous serving uses bounded queues or immediate rejection; a durable Kafka
queue is not inserted into a 200 ms request path. Async refresh/warming/telemetry
may use queues with quotas, bounded retries and quarantine. Do not retain raw
queries/identifiers in a DLQ without policy/redaction. Circuit breakers reduce
calls after measured failure; half-open probes are rate limited. Hedging is
optional only with measured tail benefit, cost caps and loser cancellation.

## 13. Bottlenecks and failure scenarios

One provider stalls: its bulkhead/timeouts contain it. Redis loss: origin
admission/load shed. Mandatory all-shard failure: 503, not empty array.
Optional malformed IDs: reject typed result and report coverage; do not corrupt
catalog identity. Late completion: immutable response prevents mutation/cache
poisoning. Correlated slowness: shared deadline and global overload control;
more threads amplify queueing rather than fix downstream saturation.

Observe stage queue/service times, provider p99/timeouts/circuit state, actual
mode/coverage, admitted/rejected work, pending calls, cost/query, relevance
cohorts and eligibility violations. P0: protect mandatory path, shed allowed
optional work, rollback recent config, inform stakeholders of degraded features.
Tests: fake-clock deadlines, late-result races, schema/identity contracts,
cache-scope isolation, quota/load/skew/soak, timeout injection and evacuation.

## 14. Replication, consistency, availability, and recovery

Aggregator caches are disposable; underlying authorities define durability.
Independent source versions are not one globally consistent snapshot. If product
requires an atomic multi-source snapshot, introduce a coordinated versioned
projection or narrow the guarantee; timestamps do not create it.

During outage, safe stale enrichment is allowed only under its field policy.
Permissions and mandatory base retrieval retain stronger boundaries. Restore
registry/config from durable versioned state, warm gradually, probe dependencies
and ramp admission. Cache replicas are not permission truth.

## 15. Trade-offs, alternatives, and future evolution

Online aggregation gives fresher independent sources but raises fan-out cost and
failure combinations. Precomputed denormalized search documents reduce p99 and
calls but introduce ingestion lag and rebuild complexity; hybridize stable
fields offline, volatile advisory fields online. Fewer services may be best MVP.

Provider onboarding needs sandbox/contract tests, timeout/size limits, quota and
ownership review. Version contracts and canary configuration, compare latency/
quality/coverage/cost, rollback with compatible clients. Protect secrets, validate
responses, restrict egress, redact queries and enforce least privilege.

**Follow-ups:** Why not `allOf().join()`? It supplies neither partial policy nor
client cancellation and can wait on unwanted branches. Why not retry all? Fan-out
amplifies load and deadline exhaustion. Is stale price okay? Advisory display only,
explicit age and authority revalidation at checkout. What if enrichment contradicts
catalog? Authority wins; record provenance/conflict rather than blend silently.

**Closing:** “I define mandatory correctness boundaries first, then overlap only
bounded work under one deadline. Provider-specific pools, quotas and typed
outcomes isolate failure. Response mode and coverage remain honest, caches bind
the whole policy/query context, and late results cannot change a completed
response. I would compare online aggregation with precomputation using measured
latency, freshness, quality and cost rather than maximizing parallel calls.”
