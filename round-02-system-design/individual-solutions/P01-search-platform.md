# P01. Product search with bounded latency and safe hybrid retrieval

> **ENGINEERING SYNTHESIS; Practice only.** Original practice, not a reported
> Target question or Target architecture. Role context: [historical S01](../../sources.md).
> Reported role/team/round, date asked and publication date: not applicable.
> Historical context inspected 30 November 2026; this answer authored 7 December
> 2026. Exact interview duration/location unknown. All numbers below are assumptions.

**60-minute route:** framing 0-5; estimates/model 5-12; contracts/storage 12-20;
architecture/flows 20-35; scaling/failures 35-48; recovery/rollout 48-55;
follow-ups/closing 55-60. This is an interactive route, not a monologue.

## 1. Clarifying questions

Are we searching products or offers? Must exact SKU queries work? Which markets,
languages, facets, personalization and restricted catalogs exist? Are displayed
price and stock advisory? Which retrieval sources may be omitted? What counts as
fresh: sink acknowledgment or actual query visibility?

Assume 10M public variants, product grouping, market filters, lexical-first
retrieval and optional vectors/reranking. Price/stock are advisory; checkout
revalidates authority. No payment or inventory reservation in this design.
Private/restricted results require current policy enforcement, not an expired
positive cache entry.

## 2. Functional requirements

Search text and exact identifiers; apply market/category/brand filters; return
bounded ranked products, lexical facet counts and an opaque cursor. Ingest
creates/updates/deletes, repair drift and change analyzer/model generations
without losing mutations. Expose actual degraded mode and index freshness.

Non-goals: training a model, ads, recommendation feeds and transactional checkout.
Semantic retrieval is an extension with measurable quality value, not mandatory
fashion.

## 3. Nonfunctional requirements and SLOs

Assume end-to-end p99 <200 ms at 10k peak QPS; 99.9% availability; 99% of ordinary
catalog commits visible within 60 seconds. Measure these independently.
Lexical-only may be an allowed successful **degraded** response; mandatory
retrieval failure is not an empty successful result.

Deletion/restriction safety has a separate policy: for immediate takedown, use a
current authoritative visibility/deny check and fail closed when unavailable.
The 60-second ordinary freshness SLO does not authorize 60 seconds of disclosure.
99.9% in a 30-day month is 43.2 minutes of error budget, not planned downtime.

## 4. Capacity estimates with explicit calculations

Decimal units; hypothetical workload, not Target traffic:

| Assumption/calculation | Result and consequence |
|---|---|
| 10M variants x 5 KB lexical source | 50 GB raw |
| 50 GB x assumed 2.5 expansion | 125 GB lexical primary index |
| 10M x 768 dimensions x 4 bytes | 30.72 GB raw vectors, excluding ANN graph |
| (125 + 30.72) GB x 2 copies | 311.44 GB before ANN/metadata/headroom |
| 1k changes/s x 2 KB x 86,400 | 172.8 GB/day raw events |
| 172.8 GB x 3 days x 3 replicas | 1.5552 TB raw Kafka payload |
| 10k QPS x 15 KB | 150 MB/s peak response payload |
| 10k QPS x assumed 80 ms mean | 800 mean in-flight requests |

Little's Law uses a mean, not p99. Six primary shards would average 20.8 GB
lexical data each, but that is only a benchmark seed: query CPU, recovery and
fan-out determine count. Budget two generations during migration: at least
622.88 GB under the same incomplete sizing assumptions. Compression, ANN
overhead, snapshots and allocator/disk watermarks must be measured.

## 5. Entities, invariants, state machines, and data model

`CatalogVariant(id, product_id, source_version, market, searchable, policy_tags,
title, price_projection, stock_projection)` is authoritative elsewhere.
`IndexDocument` additionally stores generation, model version and
embedding source version. `Generation(id, schema, analyzer, model, state,
snapshot_boundary, per_partition_offsets)` is control-plane metadata.

Invariants: source versions never regress; tombstones defeat old replay;
vector version matches current document/model; a cursor cannot silently move
between generations; mandatory eligibility is never optional.

Generation states: `BUILDING -> CATCHING_UP -> VERIFIED -> ACTIVE -> RETIRED`;
validation failure means `FAILED`, not activation. Use consensus-backed CAS
for the active-generation pointer, not a Redis lease or timestamp race.

**Worked example:** snapshot carries variant v7; live delete v9 reaches the
new index first. Its retained tombstone rejects v7 and later update v8. A v8
embedding completion is also rejected. Only an authoritative recreation v10
can become searchable. Same version/different payload is a source contract
violation requiring alert/quarantine, not arbitrary winner selection.

## 6. API design and contracts

`GET /v1/search?q=trail&market=IN&locale=en-IN&page_size=20&cursor=...`

```json
{"results":[{"variant_id":"v1","product_id":"p1"}],
 "facets":{"brand":[{"value":"sample","count":24}]},
 "mode":"lexical_only","next_cursor":"signed-opaque","request_id":"r1"}
```

Page size is capped, e.g. 100; query/filter complexity is bounded. Facets count
the eligible **lexical** match set, not just 100 fused candidates. Label any
approximation. Missing optional vector work changes mode; missing mandatory
lexical returns 503. Invalid input 400/422, quota 429, expired snapshot 410.

Cursor binds query/filter/sort fingerprint, generation, point-in-time handle,
last sort keys with stable ID tie-breaker, and expiry. Validate all bindings.
Personalized first pages may be cache-ineligible. Search GET needs no global
idempotency ledger; admin rebuild commands need scoped idempotency and audit.

## 7. Database choices, schemas, constraints, and indexes

Keep catalog SQL/service authority. Use outbox/CDC with a proven committed-change
boundary. Illustrative outbox uniqueness `(variant_id, source_version)` assumes
one canonical full-state event per version.

Elasticsearch/Solr mapping: analyzed title/description, exact keyword IDs/market/
brand/category, numeric price and policy filters. Do not use analyzed SKU for
exact lookup. Use sink-native atomic external version/CAS, never read-then-blind
write. Retain tombstone documents or a minimal durable version ledger across all
permitted replay/backfill horizons; short engine delete metadata is insufficient.

First evaluate one vector-capable engine. Separate ANN storage only when quality,
cost or scaling justifies another failure/version boundary. Redis is disposable
response cache. Durable generation registry stores compatibility and activation.
Avoid unlimited dynamic fields and arbitrary regex/wildcard queries.

## 8. High-level architecture diagram

![Search architecture, left-to-right participants](../diagrams/search-architecture.svg)

The upper path captures authoritative changes; the lower serves requests.
Serving does not synchronously read Kafka. All components are proposed.

## 9. Explanation of every component

Catalog/outbox owns truth and committed-change completeness; Kafka retains
replayable entity-keyed events; normalizer enforces schema and deterministic
projection; embedding workers isolate optional expensive enrichment; writer
conditionally applies versions/tombstones. Lexical/ANN engines retrieve bounded
candidates. Gateway enforces authentication, policy, quotas and deadlines.
Adapters isolate engine pools. Fusion deduplicates identity and combines ranks;
ranker spends a capped compute budget. Redis/coalescer reduces repeated safe
work. Registry coordinates generation compatibility; reconciliation compares
source versions/deletes and serving visibility.

Java/Kotlin implementation: typed adapter interfaces, explicit bounded executors
for blocking clients, or structured coroutines with cooperative client
cancellation. `CompletableFuture.orTimeout` does not stop the network operation;
client timeouts and bulkheads are required. Java Streams is not Kafka Streams.

## 10. Critical request sequence diagram

![Search sequence with mandatory and optional paths](../diagrams/search-sequence.svg)

Authenticate and resolve policy/generation before cache lookup. On miss, issue
lexical and vector calls concurrently; both apply mandatory filters. Require
lexical, stop optional waiting at its deadline, dedupe and fuse using reciprocal
rank fusion or calibrated signals, then bounded rerank and policy-safe response.
Do not add raw BM25 and cosine scores.

Illustrative budget: ingress/auth 20 ms, parallel retrieval 100, fusion/ranking
40, serialization/network 20, reserve 20 = 200 ms. Branch p99s do not add into an
end-to-end p99 guarantee. Load-test correlated slowdowns.

Mutation flow: commit authority/outbox -> publish -> validate -> conditional
durable sink write -> acknowledge contiguous consumed prefix. Crash after sink
write replays safely. Kafka EOS does not include arbitrary external indexes.

## 11. Scaling, partitioning, hot keys, and regional strategy

Partition mutations by stable variant ID. Repartitioning changes key assignment;
plan a migration, not an assumption that old/new partitions share order.
Bound shard fan-out and candidate count. Product grouping must not accidentally
hide all variants after filtering. Popular queries use coalescing; hot mutation
keys may coalesce only replaceable states, never required deltas/revocations.

Start with one fenced catalog write owner and regional read projections. Route
by market and observed regional freshness. During partition, safe public reads
may continue, but protected results fail closed if current policy cannot be
established. Active-active catalog writes require conflict semantics not supplied
by this design.

## 12. Caching, queues, retries, backpressure, and DLQs

Cache key includes normalized query, every filter, market, locale, policy scope,
sort, cursor/snapshot, generation and ranking/model experiment. Use fixed short
TTL, invalidation and jitter; sliding TTL can perpetuate stale hot results.
Only contract-permitted public data may use stale-while-revalidate. Separate
degraded mode or do not cache it. Short negative TTL only after healthy retrieval.

Cache failure invokes admission-limited fallback, not unlimited index traffic.
Coalescing has bounded waiters and cleanup. Optional embeddings have independent
queues/quotas. Bound retries with jitter, deadline and attempt limits; queries
have no default retry amplification. Poison latest updates go to observable
quarantine with entity/version, owner and repair tracking; “offset advanced”
does not prove freshness. Retain source logs until reconciliation proves safety.

## 13. Bottlenecks and failure scenarios

Vector timeout: lexical-only with actual mode. Lexical failure: explicit 503.
Cache outage: bounded origin fallback/load shed. Hot facet/shard: restrict query
complexity and diagnose skew. Stale embedding: reject by version/model. Poison
restriction update: fail-safe visibility policy plus urgent repair, not stale
positive cache. Bad generation: halt canary and restore **current** old generation.

P0 response: name incident commander, assess affected cohorts/correctness,
mitigate by safe rollback or optional-feature shed, communicate impact and
next update to product/SRE, preserve evidence and assign repair ownership.
Track p99/stage queue time, genuine success versus degraded mode, source-to-visible
age, oldest poison item, version conflicts, shard rejection, relevance and cost.

Tests: analyzer/schema units; shuffled replay/delete property tests; adapter and
policy contracts; integration snapshot/delete races; skewed load/soak; injected
cache/vector failures; canary and restore drills. Proposed production tests are
not claimed executed by this package.

## 14. Replication, consistency, availability, and recovery

Authority and policy have operation-specific strong boundaries; retrieval is
eventual. Replicas are not backups. Define write acknowledgment durability,
source snapshot availability and replay retention before promising recovery.
Assume derived-index RTO 4 hours only as a target requiring restore tests.
No asserted zero RPO across a source-retention gap.

Restore compatible snapshot -> replay from proven boundary -> reconcile versions
and tombstones -> verify visibility/relevance -> shift traffic progressively.
Fence old owners before failover. Quorum overlap alone is not a linearizability
proof. Keep old generation live-updated through rollback and cursor expiry.

## 15. Trade-offs, alternatives, and future evolution

Lexical-first minimizes latency/cost and preserves exact match; hybrid improves
some semantic cohorts but adds inference and consistency costs. SQL full text is
simpler at smaller scale. One search engine reduces coordination; separate ANN
allows tuning. Stable PIT cursors consume resources; keyset without snapshot has
weaker stability. Extra replicas help reads/recovery but not every hot write key.

Rollout: versioned contracts, shadow generation, count/version/delete and quality
checks, traffic canary, rollback gates for leakage, p99, freshness and NDCG. Model
dimensions/analyzers change via new generation. Encrypt traffic/storage, scope
credentials and avoid logging raw queries/PII; audit admin changes and constrain
query abuse. Main cost drivers are ANN memory, reranking, fan-out and retention.

**Answered follow-ups:** Why not exactly once everywhere? Kafka transactions
stop at supported Kafka/state boundaries; external sinks need version guards.
Why can't TTL enforce revocation? Invalidations fail and cached permission ages;
use a current safety boundary. How prove completeness? Snapshot/change boundary,
catch-up plus source/version/tombstone reconciliation, not just zero lag.

**Two-minute close:** “I keep catalog authority separate from a rebuildable
search projection. Version-aware ingestion and retained tombstones make replay,
backfills and deletes safe. Serving uses mandatory policy-safe lexical retrieval
and optional vectors within one deadline; degraded mode is explicit. I measure
quality, latency and freshness separately, and change indexes through verified
generations with a current rollback path. Lead ownership is agreeing these
contracts and operating them safely, not just drawing more services.”
