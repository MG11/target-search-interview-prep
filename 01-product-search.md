# HLD 01: a reliable product search platform

**Evidence:** engineering synthesis based on the Target Lead Engineer Search Team job requirements. This is **not** a reported Target interview question or a description of Target's internal architecture.

**Practice prompt:** design product search that receives incremental catalog changes, supports lexical and optional semantic retrieval, aggregates candidates under a strict latency budget, and remains useful during partial degradation.

## Interview timing and opening

| Minutes | Conversation |
|---|---|
| 0-5 | Scope, user journey, requirements and correctness boundaries |
| 5-10 | Capacity, entities and assumptions |
| 10-17 | APIs, authority and storage choices |
| 17-25 | Architecture and why components exist |
| 25-38 | Serving flow and incremental-indexing correctness |
| 38-48 | Partitioning, caching, hotspots and failure scenarios |
| 48-55 | Recovery, rollout, security, quality and cost trade-offs |
| 55-60 | Interviewer-selected follow-ups and two-minute closing |

Opening: “I'll separate the authoritative catalog from derived retrieval indexes, define freshness and authorization boundaries, and design ingestion and serving independently. Then I will go deep on tail latency and replay-safe indexing.”

## 1. Clarifying questions

Ask the questions that change the design:

- What does search return: products, variants, stores or offers? Are facets and pagination required?
- Do we need autocomplete, personalization and hybrid retrieval now, or is reliable lexical search the MVP?
- Are products public? Are there tenant-specific/private catalogs, restricted items or market rules?
- Must price/stock be exact at search time? Is the displayed result advisory until checkout?
- What are peak QPS, product count, mutation rate, supported markets and languages?
- What does “fresh” mean: indexing acknowledgment or actual search visibility?
- Which retrieval sources are mandatory? Can semantic retrieval/reranking be omitted on timeout?
- Is the system global? Which data has a write-owning region, and what recovery commitments exist?

**Chosen interview scope:** public retail catalog by market, keyword search, filters/facets, stable pagination, incremental updates and optional vector retrieval. Products/variants are indexed by variant ID with a parent product ID for result grouping. Inventory/price display is advisory; checkout remains outside this system and revalidates authority.

Exclude payment, transactional inventory reservation, training an embedding model, ads and a full recommendation platform. Discuss autocomplete as an extension rather than silently adding another serving workload.

**Checkpoint:** “Does lexical-first search with optional semantic retrieval and a 60-second freshness target fit the intended scope?”

## 2. Functional requirements

1. Search a market's eligible products by query text; filter by category, brand and advisory price/availability.
2. Return ranked products, permitted display fields, facets and an opaque next-page cursor.
3. Process catalog creates, edits and deletes incrementally.
4. Introduce a new schema/analyzer/model through a new index generation without downtime.
5. Support bounded lexical/vector candidate retrieval and fusion; explicitly mark allowed degraded mode.
6. Expose operators to ingestion failures, stale data and quality regressions.

A returned product must be eligible under the relevant serving policy. Search does not promise that a displayed price or stock level is guaranteed for purchase.

## 3. Non-functional requirements

All values are **illustrative, negotiated interview assumptions**:

| Requirement | Proposed target and interpretation |
|---|---|
| Serving latency | End-to-end p99 below 200 ms for supported queries within the agreed load envelope |
| Availability | 99.9% successful responses; an allowed lexical-only response is counted separately as degraded |
| Freshness | 99% of normal product changes searchable within 60 seconds, measured source commit to visibility |
| Correctness | No stale update can overwrite a newer source version; old events cannot resurrect a delete |
| Isolation | Results and cache entries cannot leak across market/tenant/authorization scope |
| Operability | Observable lag, stage deadlines, index pressure, quality, replay and generation state |

These are independent promises. A service can have good availability but unacceptable index freshness. Measure deletion and restriction propagation separately from ordinary content freshness.

For hard legal/security restrictions, the business may require synchronous authoritative filtering or an immediate deny mechanism, accepting latency/availability cost. Do not use a stale positive cache as proof of permission. Fail closed if required authorization cannot be established.

An availability target of 99.9% permits about 43.2 minutes/month in a 30-day month; this is an error-budget framing, not permission to plan that much downtime.

## 4. Capacity estimation

Use decimal units, disclose assumptions, then size with tests.

**Assumed workload:** 10M searchable variants, 10,000 peak search requests/second, 1,000 average catalog events/second, 5,000 event/second burst, one 768-dimensional float32 vector per variant, 5 KB lexical payload and 2 KB average change event.

| Calculation | Result | Design implication |
|---|---|---|
| 10M variants × 5 KB | 50 GB raw lexical payload | Index overhead and replicas must be measured |
| 768 × 4 bytes × 10M | 30.72 GB raw vectors | ANN structures and resident memory add overhead |
| 50 GB × assumed 2.5 index expansion | 125 GB lexical primary estimate | Planning estimate, not an engine guarantee |
| (125 GB + 30.72 GB) × 2 copies | 311.44 GB before ANN overhead | One primary and one replica for illustration |
| 1,000 events/s × 2 KB | 2 MB/s, 172.8 GB/day | Kafka retention can dominate mutable catalog size |
| 172.8 GB/day × 3 days × 3 replicas | 1.5552 TB of replicated raw event payload | Compression/overhead excluded; verify disk headroom |
| 10,000 requests/s × 0.2 s | About 2,000 in-flight requests if mean residence time were 200 ms | Little's Law needs mean time, not p99; conservative budgeting only |
| 10,000 requests/s × 15 KB response | 150 MB/s response payload at peak | Network and serialization are meaningful costs |

A primary shard count such as six is a **benchmark starting point**, not a conclusion from raw GB. With 125 GB lexical primary data it gives roughly 20.8 GB/shard before vector structures; query fan-out, refresh cost, recovery time and hot keys decide the actual count. A separate vector engine changes this sizing.

Plan headroom for rebuilds: two live generations roughly double derived-index storage during migration, plus ingest buffers and recovery reserve. Keep capacity estimates consistent with the chosen rollout.

**Checkpoint:** “Would you like more capacity detail, or should I move to the serving and data-correctness paths?”

## 5. Entities and data model

| Entity | Important fields |
|---|---|
| CatalogVariant | variant_id, product_id, source_version, market, title, description, brand, category_ids, price projection, availability projection, searchable |
| CatalogEvent | event_id, variant_id, source_version, operation, schema_version, commit timestamp, payload/tombstone |
| SearchDocument | variant_id, market, source_version, searchable fields, policy tags, model_version, embedding_source_version |
| IndexGeneration | generation_id, mapping_version, analyzer_version, model_version, snapshot boundary, catch-up offsets, state |
| SearchCursor | opaque/signed query fingerprint, filter/sort fingerprint, generation, snapshot handle, expiry, last sort keys |

**Authority:** catalog services own product state. The search index is a derived projection; Redis is even less authoritative.

**Invariants:**

- Accepted source versions monotonically increase for each stable variant ID.
- Deletion/restriction versions dominate older backfills or retries.
- An embedding is tagged with the catalog/model version that produced it; old asynchronous jobs cannot attach a stale vector as current.
- A cursor continues against a compatible generation/snapshot or returns an explicit expiry response.
- Eligibility is applied before retrieval and rechecked where policy demands it; shared caches do not bypass policy.

Generation lifecycle: `BUILDING -> CATCHING_UP -> VERIFIED -> ACTIVE -> RETIRED`. Failed validation leads to `FAILED`, never automatic activation. Registry changes require a conditional update so two deployments cannot race to activate conflicting generations.

Do not use timestamps as a universal version: source clocks skew and later-arriving events may describe older state. Use an authority-defined monotonic version/epoch; if the source cannot supply it, design a source-specific ordering protocol explicitly.

## 6. API design and contracts

```http
GET /v1/search?q=trail+shoes&market=IN&locale=en-IN&category=shoes&sort=relevance&page_size=20
```

```json
{
  "results": [{"variant_id": "v123", "product_id": "p12", "title": "Trail Shoe"}],
  "facets": {"brand": [{"value": "Example", "count": 24}]},
  "next_cursor": "opaque-value",
  "mode": "hybrid",
  "request_id": "request-value"
}
```

Define facet counts over the eligible lexical/filter result set for this design, **not** over an arbitrarily truncated hybrid candidate set. Exact versus approximate counts must be declared. “No results” is a valid 200 response, distinct from all mandatory retrieval sources failing.

Subsequent pages supply the same query/filter contract plus cursor. The server validates fingerprints. Reject oversized queries, excessive filters, unsupported sort and too-large page sizes with explicit 400/422; quota pressure with 429; expired snapshots with a documented 410/restart response. Mandatory backend failure produces 503, not an empty success.

Response `mode` distinguishes `hybrid` from allowed `lexical_only`. If reranking is skipped, disclose/measure the actual mode. An index-generation watermark is not a guarantee that every product is fresh; operator freshness metrics measure event visibility.

Administrative rebuild/switch APIs are authenticated, audited, idempotent and unavailable to public callers. No public search request modifies catalog authority.

Idempotency is crucial on writes/events, but ordinary search GETs should not need a global idempotency ledger.

## 7. Database selection, schema and indexes

Use existing catalog authority rather than adding a new authoritative search database. If designing its change emission, use a transactional outbox or source-supported CDC so committed mutations cannot be lost between database and event publishing.

Illustrative outbox schema:

```sql
CREATE TABLE catalog_outbox (
    event_id UUID PRIMARY KEY,
    variant_id TEXT NOT NULL,
    source_version BIGINT NOT NULL,
    operation TEXT NOT NULL,
    schema_version INT NOT NULL,
    payload JSONB,
    created_at TIMESTAMPTZ NOT NULL,
    UNIQUE (variant_id, source_version)
);
CREATE INDEX catalog_outbox_created_idx ON catalog_outbox (created_at, event_id);
```

This assumes one canonical emitted mutation per entity/version. An existing source with multiple events per version needs a different uniqueness contract.

**Elasticsearch/Solr:** analyzed `text` for title/description; `keyword` for IDs, market, brand, categories and exact facets; suitable numeric/date fields for range filters and sorting. Avoid dynamic arbitrary fields and accidental mapping explosion.

**Vector choice:** first benchmark a vector-capable version of the chosen search engine to reduce cross-system coordination. Use a separate ANN store if recall, memory tuning, scale or ownership requires it; then explicitly handle independent version/failure boundaries.

**Version application:** use sink-native atomic conditional/external-version semantics or an equivalent transactional writer. A client-side read/version comparison followed by blind write is unsafe under races.

**Deletion:** retain a versioned non-searchable tombstone document or durable version ledger until all permitted replay/backfill sources can no longer carry an older version. Do not assume an engine's short-lived delete-version metadata protects arbitrary long replays.

**Redis:** cache public bounded read responses and coalescing leases. It is disposable; it does not replace catalog/event durability.

## 8. High-level architecture diagram

### Easy-to-understand walkthrough

**Think of a search index as a shop's fast product directory.** The catalog is the official product record; the directory contains the fields needed to find products quickly. Updating the official record and updating every directory copy need not happen at exactly the same instant. Our job is to make that delay bounded and prevent old changes from corrupting the directory.

![Detailed product-search data, request and recovery paths](diagrams/product-search-detailed.png)

[Editable detailed diagram](diagrams/product-search-detailed.svg).

**Read the first lane: how products enter search.** The catalog commits a product change together with an outbox entry. The relay publishes that durable intent to Kafka, which buffers bursts and permits replay. A normalizer validates the schema and builds the search document. The writer stores it only if its authority-defined version is newer than the stored version. A deletion becomes a versioned non-searchable marker rather than simply disappearing without evidence. Search engines then refresh the indexed state so it becomes query-visible.

The durable write and refresh are separate milestones. Committing a Kafka offset after the write can be correct even if the next refresh has not happened; the freshness measurement must still wait for actual search visibility.

**Read the second lane: how a customer gets results.** The gateway resolves market/authorization, limits query complexity and starts a deadline. A compatible Redis cache hit can avoid retrieval, but cannot bypass a mandatory eligibility check. On a miss, lexical and optional vector retrieval run in parallel against the indexes from the first lane. Each relevant shard returns a bounded local candidate list. Fusion deduplicates candidates, combines rankings and optionally reranks a bounded set. The response includes permitted fields, declared facet semantics, a cursor and the actual serving mode.

The diagram's retrieval box groups the parallel branches; it is not a new database. Likewise, the cache and gateway can be in the same deployment. Separate services only where scaling, ownership or failure isolation justify them.

**Read the third lane: how we change or repair the directory.** A new generation starts from a consistent source snapshot and captured-change boundary. Snapshot and live events share the same version guard. We compare sampled source/index versions, deletion markers, counts, query relevance and lag. Only a verified generation becomes active. The previous generation remains current for rollback and existing cursors; an old but stale copy is not a safe rollback target.

### Follow one real example through the system

Suppose product `v123` has version 41, titled "Trail Shoe", and version 42 changes it to "Waterproof Trail Shoe".

1. Catalog commits version 42 and the event intent. A publisher retry may emit the event twice.
2. The writer first applies 42. The repeated 42 is an observed no-op; it does not perform a second business change.
3. Before refresh, a query can still see 41 under the agreed freshness contract. After refresh, "waterproof trail shoe" can match the changed tokens.
4. An embedding job started for 41 finishes late. Its source/model version does not match the current document, so it cannot attach a stale vector as current.
5. Version 43 deletes the product. A backfill later carrying version 40 cannot recreate it because the retained marker says 43 is newer.

For a hard legal takedown, waiting for ordinary index/cache freshness may be unacceptable. Use the agreed current visibility/deny check and fail closed if it cannot be established. Inventory and price shown in search remain advisory; checkout must validate the real purchase state.

### Why this is fast without pretending it is free

An inverted index jumps from query tokens to matching documents rather than scanning 10M products. Shards search slices in parallel; replicas provide alternate copies and read capacity. Cache avoids repeated work for popular eligible requests. The 200 ms budget limits retrieval and reranking work rather than allowing every dependency its own full 200 ms.

If a query touches six shards and each returns 100 candidates, up to 600 lexical candidates reach the coordinator before deduplication. That is bounded but still real network/CPU work. More shards do not automatically make this faster, and bounded ANN candidates are not equivalent to exhaustive recall.

**Design checks to explain aloud:** a replay cannot regress a product version; a delete cannot be undone by old data; a failed mandatory source is not an empty successful search; optional vector failure is explicitly lexical-only; a rebuild reconciles source state rather than trusting only consumer offsets.

![Product-search architecture, left to right](diagrams/search-architecture.png)

[Editable SVG](diagrams/search-architecture.svg).

The upper path handles durable incremental indexing; the lower path handles serving. This separation prevents query traffic from directly controlling mutation durability.

## 9. Explain every component and why it is needed

| Component | Responsibility and justification |
|---|---|
| Catalog + outbox/CDC | Authoritative mutations and complete committed-change capture |
| Kafka | Buffer bursts, retain replayable changes, partition by entity |
| Normalizer/enrichment | Canonical validation, deterministic projection, schema/model provenance |
| Embedding worker | Bounded asynchronous generation, version-tagged output, model rollout |
| Version-aware writer | Reject stale/duplicate mutations, preserve tombstones and durable sink outcomes |
| Lexical/vector indexes | Candidate retrieval and filters; derived, rebuildable state |
| Query gateway | Input limits, authorization/market policy, deadlines, routing and quotas |
| Retrieval adapters | Narrow typed contracts, remaining deadlines, bulkheads and source metrics |
| Fusion/ranker | Deduplicate by agreed identity, fuse ranks/calibrated scores, bounded rerank |
| Redis/coalescer | Contract-compatible cache and stampede control; failure is not data loss |
| Generation registry/control plane | Schema/model compatibility, verified activation and rollback |
| Telemetry/reconciliation | User outcomes, lag, drift, fault diagnosis and safe repair |

These are logical components; MVP deployment may combine gateway, adapters and fusion in one service. Avoid one microservice per noun without isolation/scaling benefits.

## 10. Critical request flows

![Search request and indexing/cutover sequences, left to right](diagrams/search-sequence.png)

[Editable SVG](diagrams/search-sequence.svg).

### A. Serving under a latency budget

1. Authenticate/resolve market policy and validate the query.
2. Resolve compatible active generation and validate cursor.
3. Check a policy-complete cache key; on miss coalesce equivalent requests where useful.
4. Start lexical and optional vector retrieval concurrently, each with a remaining deadline and bounded concurrency.
5. Stop waiting at the retrieval deadline. Lexical is mandatory for this design; vector is optional under the agreed degraded contract.
6. Apply eligibility filters within retrieval; deduplicate variants/products according to the result policy.
7. Fuse candidates using rank fusion or calibrated signals. Rerank only a fixed-size candidate set within its budget.
8. Assemble facets under the declared lexical facet semantics, safe display fields, cursor and actual mode.
9. Return and record stage timing/quality signals; do not cache incomplete results as complete hybrid responses.

**Illustrative 200 ms budget:** gateway/auth 20 ms; cache/routing and retrieval 100 ms; fusion/ranking 40 ms; serialization/network 20 ms; reserve 20 ms. The retrieval duration is bounded parallel waiting, not the sum of all branch durations. Real auth latency may force a different budget.

### B. Incremental mutation

1. Authority commits catalog mutation with outbox entry, or source CDC records the committed change.
2. Relay publishes to Kafka; duplicate publish is possible.
3. Consumer validates event identity/schema and projects the document.
4. Writer atomically accepts only a newer source version; stale or repeated versions become explicit observed no-ops.
5. Only after durable sink acknowledgment does the consumer commit progress.
6. A crash after writing but before committing replays safely; Kafka transactions alone do not include the external index.

For async vectors, store the source/model version and conditionally attach only to the matching current document. If no fresh vector exists, use lexical serving rather than stale-vector claims. Periodic scans repair missing enrichment.

### C. Backfill and minimal-downtime cutover

Establish a consistent snapshot and source-specific change-capture boundary. Build the new generation and replay captured subsequent mutations, with the same version guard on both snapshot and live paths. Retain deletes. Validate counts, sampled versions/hashes, visibility lag, relevance and load.

After catch-up, atomically switch the registry/alias. Existing point-in-time cursors may stay on the old generation until expiry. Continue applying changes to the old generation during the rollback window; otherwise switching back would restore stale data. Retire only after rollback and cursor/replay obligations expire.

**Checkpoint:** “Which risk should I go deeper on: stale overwrites, deleted-product resurrection, or low-latency fan-out?”

## 11. Scaling and partitioning

Kafka updates partition by stable variant ID for per-entity ordering. Consumers scale only up to partition count and downstream capacity. Partition count changes can remap keys; use a migration/catch-up strategy rather than assuming cross-generation order.

Search partitions by variant/market routing where beneficial. A high-cardinality market filter alone is not enough to justify one shard per market; query volume and size matter. Limit cross-shard aggregation and expensive high-cardinality facets.

Hot sale queries benefit from coalescing/cache. Hot product mutations may require rate-limited coalescing of replaceable states, but never drop nonreplaceable events or revocations without an explicit correctness contract.

Vector workers need separate quotas so model latency does not halt lexical freshness. Embedding cache keys include model version and canonical input fingerprint.

Regional strategy: start with a write-owning catalog region and regional replicated read indexes. Track per-region lag and route according to agreed freshness. During evacuation, retain one fenced write owner; a network partition must not create two unfenced catalog writers. Read availability may continue using safe public projections, with explicit restrictions.

A fixed amount of “more replicas” is not a substitute for load tests, skew analysis or recovery-time goals.

## 12. Caching and message queues

Cache key includes normalized query, all filters, market, locale, sort, page/snapshot, generation, model/ranking experiment and authorization scope where applicable. Anonymous/public and personalized/private requests cannot share incomplete keys.

Use fixed TTL plus generation-aware invalidation. TTL is a freshness policy, not a hard guarantee after failed invalidation. Cache only query results whose permitted staleness is explicit; use authoritative checks for safety-critical restrictions.

For first-page public queries, stale-while-revalidate may be allowed. For cursor pages, snapshot expiry bounds cache life. Negative results get shorter TTL. A degraded response uses a distinct mode/key or is not cached; otherwise a transient vector failure poisons healthy hybrid traffic.

Stampede control: per-key coalescing, jittered expiry and bounded rebuild concurrency. Cache outage falls back under limits; unrestricted DB/index fallback can cause a second outage.

Queues: Kafka buffers catalog events; async embedding work has bounded capacity and independent failure policy. Use bounded exponential backoff with jitter and remaining-budget awareness. DLQ/quarantine stores provenance/error class with alerts and a controlled replay procedure. Skipping an invalid latest update can leave an entity stale; surface and reconcile it rather than claiming full freshness.

Retries on read sources are safe only if affordable within deadline and quota. Hedging requires measured tail benefit, cancel/ignore loser work and economic justification; it is not the default.

## 13. Bottlenecks and failure scenarios

| Failure | Mechanism | Safe response |
|---|---|---|
| Vector timeout | Optional branch exceeds budget | Lexical-only if allowed; mode metric; no false hybrid cache |
| Mandatory lexical unavailable | No trusted core result | 503 rather than empty result success |
| Authorization dependency failure | Cannot establish eligibility | Fail closed for protected results |
| Shard overload | Fan-out/expensive facets/CPU pressure | Bound work, shed optional features, inspect shard skew |
| Consumer replay/reordering | Crash or redelivery | Atomic versions, deterministic IDs, explicit stale no-op |
| Old snapshot after delete | Backfill carries pre-delete state | Retained tombstone/version dominance |
| Poison record | Schema/data mismatch | Observable quarantine, ownership, repair/replay |
| Stale embedding completion | Worker returns after new catalog version | Match source/model version or discard/requeue |
| Cache loss | Sudden misses amplify backend | Bulkheads, coalescing, admission control |
| Bad generation/model | Relevance/correctness regression | Shadow validation, canary, retain current old generation for rollback |

**Incident example:** freshness lag rises while p99 grows after deployment. Confirm user impact and correctness first, compare stage timings/rejections/skew and recent changes, mitigate by rollback or shedding optional work, then investigate. Blind retries or restarting every consumer may amplify sink overload.

Metrics: end-to-end/stage p95/p99, timeouts, lexical-only mode, source-commit-to-visible latency, oldest unapplied event, DLQ count, stale-version rejects, tombstone violations, queue depth, rebalances, shard pressure and cost per query.

Relevance: offline labeled evaluation with NDCG@k/recall@k, query cohorts and zero-result rate; then controlled experiments with latency and business guardrails. Click-through alone can reward misleading ranking.

Testing: analyzer/schema unit tests; property tests for nonregressing versions; contract tests for connectors; integration duplicate/delete/backfill races; deterministic dependency timeout injection; skewed load/soak; shadow replay; backup/restore and regional evacuation. Avoid sending synthetic writes to real catalog authority.

## 14. Replication, consistency and availability

Search projections are eventual; catalog commitment and required authorization are stronger per-operation boundaries. Explain CAP during partitions, not “pick any two” in every operation.

Replicas provide redundancy and read capacity, but are not backups. Replay retention, snapshots and source authority define recoverability. A Kafka acknowledgment/replication setting must match durability goals; do not lower safety settings casually to restore throughput.

Illustrative recovery goals: catalog commitments have separate agreed RPO/RTO; derived indexes rebuild within a tested four-hour RTO and track freshness/replay gaps explicitly. Do not promise zero RPO merely because indexes are rebuildable: retention gaps or inaccessible source snapshots can prevent complete recovery.

Restore procedure: fence writers/verify topology, select compatible generation snapshot, replay from validated boundary, reconcile current versions and deletes, verify source visibility and relevance, then shift traffic gradually. Keep a known-safe rollback target.

Fencing tokens/epochs protect write ownership where multiple workers or regions can contend. Quorum overlap alone does not guarantee linearizability; source leadership/consensus and failure behavior must support the promised invariant.

## 15. Trade-offs and possible improvements

| Choice | Benefit | Cost / alternative |
|---|---|---|
| Lexical-first MVP | Reliable exact/filter search | Semantic misses; add vectors after quality evidence |
| Hybrid rank fusion | Avoids incompatible score scales | Extra retrieval latency and tuning |
| Single lexical/vector engine | Fewer consistency boundaries | May constrain ANN tuning; separate when justified |
| Async embeddings | Keeps lexical ingest responsive | Temporary lexical-only candidates; model/version repair needed |
| Source-version guard | Replay-safe latest projection | Requires reliable source contract and tombstone retention |
| Point-in-time pagination | Stable result continuation | Snapshot resource/expiry cost |
| New generation rollout | Safe mappings/model changes | Temporary double storage and duplicate ingest |

Production extras after core correctness: personalization, autocomplete, semantic query understanding, measured hedging and multiple-region writes. Each requires explicit privacy, cache, freshness and ownership changes.

Security: least-privilege connector credentials, audited control-plane changes, query/response limits, index isolation, safe text rendering and PII-safe logs. Treat catalog content as data, not agent instructions.

Deployment: backward-compatible event schemas, shadow generations, per-cohort canaries, agreed freshness/quality/p99 rollback gates and compatible artifact/config rollback. Schema/model evolution must preserve cursor contracts.

Cost: vectors/ANN memory, reranking compute, shard fan-out, replication and retained events. Budget candidate counts, cache popular public queries and select retention based on rebuild/replay needs rather than arbitrary defaults.

### Interviewer follow-ups and strong answers

**Can Kafka Streams provide exactly once here?** Within supported Kafka/state transaction boundaries, yes; an external index needs deterministic/version-checked writes and replay handling.

**Why not query SQL?** Use SQL when scale/access patterns fit. Inverted indexes, relevance/facets and retrieval-specific scaling justify a search engine for this workload, while SQL/catalog authority remains authoritative.

**Why not add BM25 and cosine directly?** Their scales/distributions differ. Use rank fusion or calibrated/learned signals, validated by relevance evaluation.

**What if every result source is down?** Return a documented failure or a separately agreed stale safe fallback. Never turn outage into a valid empty search.

**How do you know the new index is complete?** Proven snapshot/change boundary, replay catch-up, count/version/tombstone reconciliation and sampled query/quality validation; a green consumer alone is insufficient.

**Does cache TTL guarantee revocation correctness?** No. Safety-critical authorization must use an appropriate authoritative/revalidation boundary.

### Two-minute spoken closing

“I would keep the catalog authoritative and make search a versioned, rebuildable projection. Committed changes flow through CDC or an outbox into Kafka, and the writer applies only newer entity versions, retaining deletion information across replay. Serving starts with policy-safe lexical retrieval and adds vector candidates and reranking only within a bounded latency budget. Partial degradation is an explicit product contract, not an invisible fallback. I would measure relevance, freshness and tail latency independently, validate new generations with shadow traffic and reconciliation, and keep a current rollback generation. The Lead-level focus is preserving correctness while making latency, cost, rollout and partner boundaries explicit.”
