# H05. Zero-downtime index and embedding-model migration

> **Provenance:** ENGINEERING SYNTHESIS. **Practice only**: this is not a
> reported Target interview question. It was chosen from your relayed recruiter
> guidance ([R3-S01](../sources.md#user-supplied-and-role-evidence)) and the
> role's incremental-correctness and minimal-downtime requirements
> ([R3-S02](../sources.md#user-supplied-and-role-evidence)).
>
> - **Context only:** the Google Cloud and Target article
>   ([R3-S13](../sources.md#official-and-public-engineering-context)) describes
>   a search overhaul with hybrid retrieval. It isn't evidence of how Target
>   migrates indexes.
> - **Dates:** no date asked (original practice).
> - **Supplemental knowledge:** Elasticsearch alias and snapshot behavior and
>   CDC snapshot boundaries are general engineering knowledge, not material
>   read for this round.
> - **Assumptions:** every number is an interview assumption.
> - **Related root answer:** [T07](../../questions/T07-search-migration.md)
>   covers a SQL-to-Elasticsearch migration. This answer covers a new index
>   generation with a new embedding model, which adds the vector-space problem.

**Practice prompt:** the live product index G1 uses analyzer v3 and a 768-dim
embedding model E1. You need G2 with analyzer v4, a new 1024-dim model E2 and
a new ranker. Migrate 10M variants with no downtime and no lost updates or
deletes, never mixing vector spaces, with shadow evaluation, an atomic cutover
and a rollback that stays current. What happens on corruption or region loss
midway?

## Prerequisites

Have these ready before the 60-minute route. They are background, not
dependencies: the answer below stands alone. Do the self-check first and open a
link only for a question you can't answer in about a minute.

| Prerequisite | Type | Why this answer needs it |
|---|---|---|
| [H01 Hybrid product search](H01-hybrid-product-search.md) | Earlier answer | The index, embeddings and serving path being migrated |
| [H03 Near-real-time indexing](H03-near-real-time-indexing.md) | Earlier answer | The versioned projection log and monotonic writes that make dual apply and replay safe |
| [C3 Embeddings, similarity and ANN indexes](../concepts.md#c3-embeddings-similarity-and-ann-indexes) | Concept | A new model re-embeds every document, and two vector spaces never mix |
| [C6 Refresh, flush and segment merges](../concepts.md#c6-refresh-flush-and-segment-merges) | Concept | Backfill tuning and merge pressure during a bulk load |
| [C10 Ranking and retrieval metrics](../concepts.md#c10-ranking-and-retrieval-metrics) | Concept | Shadow-evaluation metrics and guardrails for the cutover decision |
| [T07 SQL to Elasticsearch without downtime](../../questions/T07-search-migration.md) | Refresher | Catch-up, verification and an atomic routing or alias switch |
| [T02 Lexical plus vector search](../../questions/T02-hybrid-search.md) | Refresher | Changing the embedding model |

**Self-check**

1. Why can't one request combine vectors from the old and new embedding models?
   ([C3](../concepts.md#c3-embeddings-similarity-and-ann-indexes))
2. What makes the cutover atomic, and what must stay current until the rollback
   window closes? ([T07](../../questions/T07-search-migration.md))
3. What do you change for a bulk backfill that you must not change for the live
   fast lane? ([C6](../concepts.md#c6-refresh-flush-and-segment-merges))

## 60-minute interview route

| Minutes | Sections | Conversation |
|---|---|---|
| 0-5 | 1 | What changes, why in-place updates fail, rollback window, regions |
| 5-12 | 2-4 | Requirements, gates, backfill and embedding math, dual cost |
| 12-20 | 5-7 | Serving bundle, migration state machine, invariants, manifest and schemas |
| 20-35 | 8-10 | Build, catch-up, verification, shadow, canary, cutover, rollback |
| 35-48 | 11-13 | Region order, throttling, deletes, corruption and failures |
| 48-55 | 14-15 | Recovery, RPO and RTO, alternatives to a full reindex |
| 55-60 | Close | Follow-ups and the two-minute summary |

## 1. Clarifying questions

| Question | Why it matters | Assumption |
|---|---|---|
| What changes: analyzer, mapping, embedding model, projection logic, ranker? | Decides whether a new generation is needed | Analyzer v4, E2 at 1024 dims and ranker R7: a new generation |
| Can E1 and E2 vectors be compared? | Mixing is only safe if they share a space | No; different models never share a space, even at equal dimensions |
| How long must rollback stay possible? | Sizes the dual-running cost | 7 days after 100% |
| Does the source projection logic change? | Decides whether we need a new projector | No (case A); case B is discussed in section 9 |
| Regions? | Ordering and failover capacity | Two active-active regions, each sized for 100% |
| Cursor lifetime? | Old cursors must finish on their generation | 10 minutes |

**Why not update in place:** analyzers and vector dimensions are fixed index
mapping properties in Lucene-based engines. Re-embedding in place would leave a
window where some documents hold E1 vectors and others E2, so neighbors would
be meaningless.

## 2. Functional requirements

1. Build G2 from a consistent snapshot plus the change stream after it, without
   pausing writes.
2. Apply live changes to both G1 and G2 until G1 retires, including deletes.
3. Embed every document with E2 before G2 serves any traffic. Never write an E1
   vector into G2.
4. Verify completeness by reconciliation and quality by offline and shadow
   evaluation.
5. Ramp traffic by cohort; switch atomically per request; roll back in seconds
   to a G1 that is still current.
6. Recover from corruption and region loss at any stage.

## 3. Nonfunctional requirements and SLOs

| Property | Target (assumption) |
|---|---|
| Downtime | Zero; serving p99 stays ≤ 200 ms during the build |
| Lost changes | Zero: no missing update or delete in either generation |
| Vector-space safety | 0 requests mixing encoder and index versions |
| Freshness during migration | Both generations within H03's freshness SLOs |
| Rollback time | ≤ 1 minute to route 100% back to G1 |
| Rollback freshness | G1 consumer lag ≤ 5 minutes throughout the window |
| Eligibility | 0 ineligible items on either generation |

## 4. Capacity estimates

**Assumptions:** H01's layout (10M variants, 8 shards, 11 copies, 2 regions),
bulk indexing at 5,000 docs/s per region (625 per primary shard, an assumption
to measure, because HNSW insertion dominates), one GPU encodes 2,000 docs/s,
and H03's live rate of about 2,700 projected writes/s.

| Quantity | Calculation | Result |
|---|---|---|
| E2 float32 vectors | 10M × 1024 × 4 B | 40.96 GB |
| E2 int8 vectors | 10M × 1024 × 1 B | 10.24 GB |
| HNSW graph (M = 16, 32 links at layer 0) | 10M × 32 × 4 B | 1.28 GB |
| G2 per shard primary | 5 GB lexical + 5.12 + 1.28 + 0.16 | 11.56 GB |
| G2 primary per region | 8 × 11.56 GB | 92.5 GB (G1: 79.7 GB) |
| Bulk backfill | 10M / 5,000 docs/s | 2,000 s ≈ 33 min |
| Peer recovery to 10 more copies per shard | 11.56 GB × 10 × 8 | 925 GB per region; about 15 min at 1 GB/s |
| E2 embedding backfill | 10M / 2,000 docs/s | 5,000 s per GPU; 4 GPUs ≈ 21 min |
| Embedding store | 10M × 4 KB | about 41 GB |
| Live dual apply | 2,700 writes/s × 2 generations | 5,400 writes/s per region |
| Live dual embedding | 200 catalog changes/s × 2 models | 400 encodes/s; one GPU each |
| Shadow traffic | 5% × 7,000 retrieval QPS = 350 QPS × 16 shard calls | 5,600 shard RPCs/s |
| Replay after an hourly snapshot | 2,700/s × 3,600 s = 9.72M writes at 20,000/s | 486 s ≈ 8 min |
| Dual-running window | 1 day build + 2 days shadow + 3 days ramp + 7 days rollback | about 13 days of roughly 2× search nodes |

The math says the build is quick (under 2 hours end to end). Most of the cost
is the **dual-running window**, so the rollback window is a business decision
with a price, not a default.

## 5. Entities, invariants and data model

**Serving bundle:** the unit of cutover is not an index. It's a versioned
manifest:

```json
{"manifest_id": 42, "index": "products_g2", "vector_field": "emb_e2_1024",
 "query_encoder": "E2@sha256:9c1e", "analyzer": "v4", "ranker": "R7", "fusion": "rrf-k60-v3"}
```

**Migration state machine:**

```text
PLANNED -> BUILDING -> CATCHING_UP -> VERIFYING -> SHADOW -> CANARY(1, 10, 50%) -> SERVING_100 -> RETIRING -> DONE
SHADOW, CANARY or SERVING_100 -> ROLLED_BACK (traffic on G1; G2 kept or rebuilt as G3)
BUILDING, CATCHING_UP or VERIFYING -> ABORTED (G2 deleted; nothing was served)
```

Each arrow is a **gate** checked by the control plane, not a person's
judgement in the moment (section 10).

**Invariants:**

- **M1, one vector space per request:** a request uses exactly one manifest, so
  the query encoder always matches the index's document encoder. The vector
  field name includes the model version, so a mismatched pair fails loudly
  instead of returning plausible garbage.
- **M2, completeness before exposure:** no user sees G2 until reconciliation
  shows ID and version parity and E2 coverage of eligible documents is 100%.
- **M3, monotonic versions in both generations:** both sinks use H03's
  `(epoch, version)` gate with `external_gte`, so snapshot and live writes can
  race safely and a stale write never resurrects a delete.
- **M4, current rollback:** G1 keeps consuming live changes until retirement.
- **M5, atomic switch:** the manifest changes by one versioned write. Requests
  and cursors pin a `manifest_id`.
- **M6, deliberate retirement:** G1 is deleted only after the rollback window,
  cursor expiry and an explicit sign-off.

## 6. API design and contracts

**Migration control plane (internal):**

```text
POST /v1/migrations                  {from_manifest: 41, target_spec: {...}}           -> {migration_id, state: PLANNED}
POST /v1/migrations/{id}/advance     {to_state: "CANARY", percent: 10, expected_version: 7}
     -> 200 {state, gates: [{name, value, threshold, passed}]}
     -> 409 if the gates fail or the version is stale
POST /v1/migrations/{id}/rollback    {reason}                                          -> {state: ROLLED_BACK, serving_manifest: 41}
GET  /v1/migrations/{id}             -> {state, lags, coverage, reconciliation, shadow_diffs, gates}
```

- `advance` is idempotent on `(id, to_state, percent)` and uses optimistic
  concurrency (`expected_version`), so two operators can't race the state.
- `rollback` is always allowed and never gated.

**Atomic routing:** the search API reads the rollout record:

```json
{"region": "r1", "default_manifest": 41, "canary_manifest": 42, "canary_percent": 10,
 "unit": "visitor_id", "salt": "mig-g2", "version": 19}
```

Assignment is `hash(salt + visitor_id) mod 100 < percent`, so a visitor sticks
to one bundle. The same assignment feeds exposure logging for
[H08](H08-relevance-evaluation.md).

**Elasticsearch alias form**, if a shared alias is used for non-vector readers
(one request, applied atomically):

```json
POST _aliases
{"actions": [
  {"remove": {"index": "products_g1", "alias": "products-serving"}},
  {"add":    {"index": "products_g2", "alias": "products-serving"}}]}
```

The alias alone can't switch the query encoder, so the search API queries the
concrete index named in its manifest.

## 7. Storage, schemas and indexes

| Store | Schema | Notes |
|---|---|---|
| `migration` (Postgres) | `id PK, from_manifest, to_manifest, state, gates JSONB, version INT, updated_by, updated_at` | Optimistic concurrency; full audit log |
| `serving_manifest` | `manifest_id PK, index, vector_field, query_encoder, analyzer, ranker, fusion, created_at` | Immutable rows |
| `rollout` | `region PK, default_manifest, canary_manifest, canary_percent, salt, version` | One row per region |
| Embedding store (KV) | key `(content_hash, model_version)` → vector bytes, `created_at` | Reused when unchanged text appears again |
| Index `_meta` | `generation, analyzer, encoder, source_offsets, snapshot_id` | Read and checked when a manifest loads |
| Reconciliation | `bucket (0..4095), source_hash, g1_hash, g2_hash, checked_at` | Same 4,096 buckets as H03 |

**G2 mapping** (only the changed parts):

```json
{"_meta": {"generation": 2, "encoder": "E2@sha256:9c1e", "analyzer": "v4"},
 "properties": {
   "title": {"type": "text", "analyzer": "product_v4"},
   "emb_e2_1024": {"type": "dense_vector", "dims": 1024, "index": true,
                    "similarity": "cosine", "index_options": {"type": "int8_hnsw"}},
   "emb_status": {"type": "keyword"},
   "catalog_version": {"type": "long"}, "price_version": {"type": "long"},
   "inventory_version": {"type": "long"}}}
```

`emb_status` is `ok` or `missing`. A document without its E2 vector is still
searchable lexically, but it never borrows an E1 vector.

## 8. High-level architecture

![Index and embedding migration architecture, left to right](../diagrams/h05-index-migration-architecture.png)

[Editable SVG](../diagrams/h05-index-migration-architecture.svg) ·
[text companion](../diagrams/text-diagrams.md#h05-index-migration-architecture)

- **Source lane:** authority topics → the H03 projector → the compacted
  projection log, keyed by `variant_id`, with versions and tombstones.
- **Build lane:**
  - Snapshot export at recorded offsets O_s → bulk loader into G2.
  - E2 embedding pipeline with a content-hash cache.
  - Two independent live sinks, G1 and G2, each a separate consumer group with
    its own offsets.
- **Verify lane:** reconciler, offline evaluation, shadow mirror and diff store.
- **Serve lane:** manifest and rollout service → search API → G1 or G2, with
  the matching query encoder.
- **Operations lane:** hourly snapshots to object storage with offsets,
  region-by-region rollout and the rollback switch.

## 9. Component responsibilities

| Component | Responsibility | Failure behavior |
|---|---|---|
| Snapshot exporter | Reads the projection log up to end offsets O_s, captured at start; writes partitioned files | Restartable per partition from its checkpoint |
| Bulk loader | Writes snapshot documents into G2 with `external_gte`; refresh off and 0 replicas during the load | 409 is success; throttled so serving p99 holds |
| E2 embedding pipeline | Embeds by content hash; validates norms, NaNs and per-category drift | Bad vectors are quarantined as `emb_status=missing` |
| Live sink G1 | Unchanged from today; keeps the rollback current | Lag alert at 5 minutes |
| Live sink G2 | Consumes from O_s; same version gate; looks up E2 vectors | Lag can't block G1 (separate group) |
| Reconciler | Bucket hashes of `(id, versions, visible)` for source, G1 and G2; drill-down; repair | Mismatch blocks the gate |
| Shadow mirror | Sends sampled live queries to G2 after the user response; writes diffs | Lowest priority; dropped under load |
| Manifest and rollout service | Versioned bundles and per-region percentages | Pods keep their last good copy if it's down |
| Search API | Pins one manifest per request; embeds the query with that manifest's encoder | Rejects a manifest whose index `_meta` disagrees |
| Snapshot service | Hourly incremental index snapshots, each storing the sink offsets captured before it started | Restore plus replay (section 14) |

**Case B, projection logic changes too:** run projector v2 as a new Kafka
Streams application id with new state and a new output topic. Bootstrap it from
authority snapshots and CDC positions recorded at snapshot start (H03), then
feed G2 from `search-projection.v2`. G1 keeps reading v1.

## 10. Critical request sequence

![Index migration sequence, left to right](../diagrams/h05-index-migration-sequence.png)

[Editable SVG](../diagrams/h05-index-migration-sequence.svg) ·
[text companion](../diagrams/text-diagrams.md#h05-index-migration-sequence)

### A. Build and catch up

1. Create `products_g2` with the new mapping, refresh off and 0 replicas.
2. Record end offsets O_s for every projection-log partition. Export the
   snapshot up to O_s, including tombstones still inside their 30-day
   retention, so a late stale write can't resurrect a deleted item in G2.
3. Start the G2 live sink **from O_s**, at the same time as the bulk load.
4. **Race example:** the snapshot holds variant 44120931 at catalog version 5.
   A live delete at version 6 reaches G2 first as a soft-delete document. The
   bulk write of version 5 then gets 409 under `external_gte` and is counted as
   success. The item stays deleted.
5. The E2 pipeline fills vectors. Documents wait at `emb_status=missing` until
   their vector lands.
6. Gate to VERIFYING:
   - G2 sink lag ≤ G1 sink lag + 5 s.
   - E2 coverage of eligible documents is 100%.
   - Replicas are allocated and refresh is back to 1 s.

### B. Verify and shadow

- **Reconciliation:** all 4,096 bucket hashes match between source and G2,
  apart from documented mapping differences.
- **Offline evaluation** on the judged set ([H08](H08-relevance-evaluation.md)):
  - NDCG@10 must not fall more than 0.5% below G1.
  - ANN recall@100 against exact search must be ≥ 0.95.
  - The identifier golden set must be 100% at rank 1.
- **Shadow (2 days, 5%):** compare top-10 overlap and rank-biased overlap,
  zero-result rate, p99, error rate and eligibility violations, which must be
  0. People judge the 200 largest diffs each day.
- Shadow calls write no cache entries and no impressions, so click logs stay
  clean.

### C. Canary and cutover

1. Raise `canary_percent` to 1, then 10, then 50. Each step holds for at least
   24 hours; the 1% step can be shorter.
2. Guardrails at each step ([H08](H08-relevance-evaluation.md)):
   - p99 ≤ 200 ms.
   - Zero-result rate within 0.2 percentage points.
   - Conversion non-inferior.
   - Error rate at or below baseline.
3. At 100%, write `default_manifest = 42`. One versioned write; pods pick it up
   within seconds. Each request is consistent on its own, so a few seconds
   where pods differ is harmless.
4. Cursors carry `manifest_id`, so old cursors finish on G1 for up to 10
   minutes.
5. Result-cache keys include `manifest_id`. Warm G2's cache by replaying the
   top 10k head queries before the step to 100%, so it doesn't arrive cold
   (+43% retrieval load, [H04](H04-distributed-serving.md)).

### D. Rollback (failure path)

1. A guardrail trips at 50%, for example zero results up 0.6 points in
   furniture.
2. Automation writes `canary_percent = 0` and `default_manifest = 41`. Traffic
   is on G1 within a minute.
3. G1 is current because its sink never stopped (M4). E1 query encoding is
   still deployed.
4. If G2's data is wrong, G2 cursors are invalidated with an explicit
   "restart search" code. If only quality regressed, they may finish.
5. Fix the cause and build **G3**. Never patch a generation that has served
   users in place.

## 11. Scaling, partitioning, hot keys and regions

- **Isolation:** build G2 on a separate node pool in each region (blue/green).
  Bulk indexing and HNSW construction can't hurt G1's p99, and rollback is
  purely a routing change. The cheaper alternative, the same cluster with a
  throttled build, is in section 15.
- **Throttling:** the bulk loader adapts its rate to G2 merge pressure. Peer
  recovery is throttled; embedding GPUs are separate from query encoders.
- **Hot keys:** none new. The shadow mirror samples by query hash so head
  queries don't dominate the diffs.
- **Regions, one at a time:**
  1. Region r1 goes through shadow and canary to 100%.
  2. Region r2 starts only after r1 has been stable for 48 hours.
  3. Never migrate both at once. Each region builds its own G2 from its regional
     log, because the index is derived data.
  4. Pause any migration step while the other region is degraded, so failover
     capacity stays intact.

## 12. Caching, queues, retries, backpressure and DLQs

| Concern | Choice |
|---|---|
| Caches | Result, cursor and query-embedding keys include `manifest_id` or encoder version; nothing mixes |
| Queues | Two consumer groups on one log: G2's lag can't stall G1 |
| Retries | Sink retries with jitter; 409 is success; bulk retries are idempotent |
| Backpressure | The bulk loader slows on G2 merge or queue pressure; the shadow mirror drops first |
| DLQs | Documents failing mapping validation go to `migration-dlq.v1` with the reason; any DLQ entry blocks the VERIFYING gate until resolved |

## 13. Bottlenecks and failure scenarios

| Failure | Detection | Response |
|---|---|---|
| Bulk loader crashes midway | Checkpoint stale | Restart from per-partition checkpoints; version gates make overlap safe |
| G2 sink lags | Lag metric | It can't affect G1; the gate waits |
| Bad E2 vectors (NaN, constant, drift) | Validation in the pipeline | Quarantine and re-embed; the coverage gate blocks |
| Encoder and index mismatch | `_meta` check when a manifest loads | Manifest rejected; versioned field names make queries fail loudly |
| Logical corruption in G2 (analyzer bug, wrong field mapping) | Reconciliation, golden sets, guardrails | Roll back to G1 in seconds; build G3 |
| Physical segment corruption | Checksum failure | The engine recovers from a healthy copy; if every copy is bad, restore plus replay |
| Snapshot older than log retention | Offset no longer available | Re-snapshot; never "fill in" the gap |
| Region lost during canary | Health checks | Global load balancer sends traffic to the other region on its own bundle; migration paused |
| Region lost after cutover | Same | The other region serves; rebuild the lost one (section 14) |
| G1 lag grows during the window | Lag > 5 minutes | Page: rollback safety is at risk |
| Operator mistake | Audit log, optimistic concurrency | Rollback is one ungated call |

## 14. Replication, consistency, availability and recovery

- **Consistency model:** each generation is an eventually consistent projection
  of the same log with the same version gates, so G1 and G2 converge on the
  same document states (M3). Freshness differs only by lag.
- **Per-request consistency:** one manifest per request and cursor (M1, M5).
- **Snapshots:** hourly incremental snapshots of the serving generation to
  object storage, replicated across regions. Each records the sink offsets
  captured **before** it started.
  - Replaying from those offsets can only re-apply writes, which are
    idempotent, never skip them.
- **Restore math:**
  - Moving 92.5 GB at 0.5 GB/s takes about 3 minutes; allow 15 to 30 minutes
    with allocation.
  - Then replay at most 1 hour of writes in about 8 minutes.
  - RTO ≈ 25 to 40 minutes per region, during which the other region serves.
- **RPO:** effectively 0 for the index, because Kafka retains 7 days and the
  authorities remain the source of truth.
- **Region rebuild:** restore the latest snapshot in the new region and replay
  from its offsets. If no snapshot exists, rebuild from the compacted projection
  log, as in the migration itself.

## 15. Trade-offs, alternatives and future evolution

| Option | Pros | Cons | When to choose it |
|---|---|---|---|
| New generation on a separate node pool (chosen) | Full isolation; trivial rollback | About 2× nodes for about 13 days | Analyzer, mapping and model changes together |
| New generation on the same cluster | No new nodes | Build competes with serving; needs memory headroom | Small indexes or off-peak builds |
| New vector field in the existing index | No alias change; lexical untouched | Updates rewrite whole documents anyway; two graphs in memory; slower merges | Model-only change with spare memory |
| Search-time synonym reload | No reindex | Only covers search analyzers | Synonym or stopword updates |
| Ranker-only change | No index work | None for the index | New model over the same features |
| Shorter rollback window | Cheaper | Less time to see weekly effects | When A/B readout is fast and the change is low risk |

**Evolution:** keep embeddings in a versioned store, so future model changes
only re-embed changed content. Automate the whole state machine with
gate-driven promotion. Consider a model-compatible adapter (projecting E1 into
E2 space) only with measured recall; never by assumption.

## Cross-cutting concerns

- **Security and privacy:** shadow diffs contain queries, so they get the same
  retention and access controls as query logs. Production data never goes to
  test clusters without approval.
- **Idempotency:** every write is version gated; checkpoints are per
  partition; control-plane calls are idempotent with optimistic concurrency.
- **Observability:**
  - Per-generation sink lag
  - E2 coverage and quarantine counts
  - Bucket mismatch counts
  - Shadow overlap and RBO by category
  - Guardrail dashboards per canary step
  - Manifest version per pod
  - Rollback readiness: G1 lag
- **Testing:**
  - Property test: random interleavings of snapshot and live writes must end in
    the version-order state.
  - Fault tests: kill the bulk loader, kill G2 sink pods.
  - Rollback drill before every canary step.
  - Restore-plus-replay drill each quarter.
  - Region failover during a canary in staging.
- **Cost drivers:** dual nodes for the window, GPU hours for embedding (about
  1.4 per full re-embed), shadow traffic at 5%.

## Interviewer follow-ups

1. **"Why not re-embed in place?"** During the re-embed, the graph would hold
   two vector spaces and neighbors would be meaningless. Dimensions may differ
   too. A new generation keeps every request in one space.
2. **"How do you prove G2 has everything?"** Offsets plus reconciliation. The
   live sink starts exactly at the snapshot's end offsets, version gates make
   races safe, and 4,096 bucket hashes must match before exposure.
3. **"What breaks if you flip the alias before the encoder?"** E1 query vectors
   hit E2 documents. That's why the cutover unit is a manifest binding index,
   encoder and ranker, and why vector fields are named by model.
4. **"How do deletes survive the backfill?"** The snapshot carries tombstones
   inside their retention, deletes are soft-delete documents with versions, and
   `external_gte` rejects older writes.
5. **"Offline says better, online says worse?"** The online guardrails win.
   Roll back, inspect the shadow diffs by segment, then fix and rebuild.
6. **"Region dies mid-migration?"** Each region serves one bundle, so failover
   is to whatever the other region serves. Pause the migration, rebuild the lost
   region from a snapshot plus replay, then resume.
7. **"Can you avoid the 2× cost?"** Build on the same cluster off-peak, or add
   a new vector field when only the model changes. Shorten the window when the
   change is low risk. I'd show the cost per day of the window to decide.
8. **"How do you handle a source schema change at the same time?"** Use
   versioned event schemas and run a v2 projector into a v2 topic (case B). G1
   keeps reading v1 until retirement.

## Two-minute spoken close

"I treat the cutover unit as a serving bundle: index generation, query
encoder, analyzer and ranker, published as one versioned manifest. Requests
and cursors pin it, so vector spaces never mix.

I build G2 on separate nodes. I record the projection log's end offsets,
export a snapshot up to them including live tombstones, and start G2's own
consumer from exactly those offsets. Both paths use the same version gate, so
a stale snapshot write can't resurrect a delete. E2 vectors come from a
content-hash embedding pipeline, and G2 can't serve until coverage is 100% and
reconciliation buckets match.

Then shadow at 5%, canary from 1 to 10 to 50%, with guardrails on p99, zero
results and conversion, and an atomic manifest switch at 100%. G1 keeps
consuming the whole time, so rollback is a one-minute routing change to
current data.

Regions go one at a time with a 48-hour gap, and hourly snapshots with
recorded offsets make corruption or region loss a restore plus an 8-minute
replay. The main cost is about 13 days of dual capacity, which I'd show the
business explicitly."
