# H06. Low-latency ranking feature store

> **Provenance:** ENGINEERING SYNTHESIS. **Practice only**: this is not a
> reported Target interview question. It was chosen from your relayed recruiter
> guidance ([R3-S01](../sources.md#user-supplied-and-role-evidence)) and the
> role's ranking, Redis and tight-deadline serving requirements
> ([R3-S02](../sources.md#user-supplied-and-role-evidence)).
>
> - **Official documentation read for this answer:** Feast's point-in-time
>   join page ([R3-S16](../sources.md#official-and-public-engineering-context)).
>   It anchors a feature's TTL to each historical entity timestamp, not to the
>   time the training job runs. It also shows that a late backfill with an
>   earlier event time can leak into training. This answer adds a second
>   condition, availability time, which a default as-of join may not enforce.
> - **Dates:** no date asked (original practice).
> - **Supplemental knowledge:** GBDT missing-value handling, Redis cluster
>   behavior and JVM off-heap memory are general engineering knowledge, not
>   material read for this round.
> - **Assumptions:** every number is an interview assumption.
> - **Related root answers:** [T06](../../questions/T06-redis.md) covers Redis
>   caching and failure, and [T04](../../questions/T04-kafka-streams.md) covers
>   Kafka Streams. This answer covers ranking features, not response caching.

**Practice prompt:** the product-search reranker scores the top 200 fused
candidates for each query within a 30 ms slice of a 200 ms budget. Design the
feature store behind it. Prevent online and offline skew, build point-in-time
correct training data, batch the reads, handle stale and missing features and
hot keys, version features and models, and define the fallback when features
are unavailable.

## Prerequisites

Have these ready before the 60-minute route. They are background, not
dependencies: the answer below stands alone. Do the self-check first and open a
link only for a question you can't answer in about a minute.

| Prerequisite | Type | Why this answer needs it |
|---|---|---|
| [H01 Hybrid product search](H01-hybrid-product-search.md) | Earlier answer | The reranker whose features this store serves |
| [H04 Distributed serving](H04-distributed-serving.md) | Earlier answer | The deadline the batched feature read must fit, and the degrade rules when it can't |
| [C7 Kafka ordering, offsets and transactions](../concepts.md#c7-kafka-ordering-offsets-and-transactions) | Concept | Streaming feature updates, keying, hot keys and replay |
| [C9 Resilience patterns](../concepts.md#c9-resilience-patterns) | Concept | Timeouts, bulkheads and the fallback when features are missing |
| [C10 Ranking and retrieval metrics](../concepts.md#c10-ranking-and-retrieval-metrics) | Concept | Offline metrics and online guardrails for a new feature or model version |
| [T06 Search caching and Redis failure](../../questions/T06-redis.md) | Refresher | TTL semantics, stampedes and Redis loss in the online path |
| [T04 Kafka Streams, joins, windows and late events](../../questions/T04-kafka-streams.md) | Refresher | Windowed aggregates and late events behind streaming features |
| [Feast: point-in-time joins](https://docs.feast.dev/getting-started/concepts/point-in-time-joins) | Official docs | Feature TTL anchored to the historical entity timestamp |

**Hands-on:** from the repo root, run `python3 -m practice.demo search-hld`. The
`as-of:` line shows the late-backfill leakage example
([what each line shows](../../practice/README.md)).

**Self-check**

1. In a point-in-time join, what timestamp is a feature's TTL measured from?
   ([Feast](https://docs.feast.dev/getting-started/concepts/point-in-time-joins))
2. A backfill writes a value with event time 10:30 that became available only
   the next day. Why must a 10:45 impression's training row not see it?
   ([practice guide](../../practice/README.md))
3. The feature store misses its deadline. Does ranking wait, fail or fall back,
   and why? ([C9](../concepts.md#c9-resilience-patterns))

## 60-minute interview route

| Minutes | Sections | Conversation |
|---|---|---|
| 0-5 | 1 | Model type, feature groups, freshness, personalization scope |
| 5-12 | 2-4 | Requirements, the 30 ms slice, read fan-out and memory math |
| 12-20 | 5-7 | Timestamps, invariants, contracts, online and offline schemas |
| 20-35 | 8-10 | Hybrid local-remote design, the ranking path, the training join |
| 35-48 | 11-13 | Hot keys, streaming skew, stale and missing data, failures |
| 48-55 | 14-15 | Recovery, logging versus point-in-time joins, alternatives |
| 55-60 | Close | Follow-ups and the two-minute summary |

## 1. Clarifying questions

| Question | Why it matters | Assumption |
|---|---|---|
| What model ranks? | Tree models handle missing values natively, while neural rankers need embeddings and accelerators | A LambdaMART-style GBDT with about 110 features over the top 200 |
| Which feature groups exist? | Each group has a different key, cardinality and freshness | Item static, item fast, query-item, user and request-time |
| How fresh must fast features be? | It decides between a stream and a batch job | Item click and cart rates: p99 age 2 minutes or better |
| How much personalization? | User features change keys, privacy and hot keys | Light: about 30 affinity and price-band features for signed-in users |
| Where does training data come from? | Logging served values and joining history have different costs | Impression and outcome logs from [H08](H08-relevance-evaluation.md) |
| Who owns features? | Contracts span teams | The search team owns the store; feature owners own definitions |
| Is a default allowed when data is missing? | A zero CTR means "bad", not "unknown" | No silent zeros; missing is explicit |
| Multi-region? | Replication of user features | Two regions, each serving independently |

## 2. Functional requirements

1. Return a feature vector for each of 200 candidates plus query, user and
   context features inside the ranking slice.
2. Ingest batch features daily or hourly and streaming features continuously.
3. Produce point-in-time correct training data for any historical impression.
4. Log the exact feature values each served ranking used.
5. Register versioned feature definitions with types, TTLs and missing
   policies, plus model feature contracts.
6. Detect online and offline skew and feature drift before and after a model
   ships.
7. Degrade safely when any feature group is stale, missing or slow.
8. Delete a user's features on request and honor personalization opt-out.

## 3. Nonfunctional requirements and SLOs

| Area | Target (assumption) |
|---|---|
| Feature fetch | p99 8 ms or less, inside the 30 ms rerank slice |
| Whole ranker call | p99 25 ms or less at 7,000 rankings per second |
| Freshness | Item fast p99 age 2 minutes or better; user 2 hours; query-item and item static 36 hours |
| Correctness | Zero training rows using a value that wasn't available at the impression time |
| Skew | Under 0.5% of sampled values differ online versus offline, per feature |
| Availability | The ranker degrades rather than fails; it's an optional dependency in [H04](H04-distributed-serving.md) |
| Durability | All online data is rebuildable from the offline store and Kafka |
| Privacy | Pseudonymous user keys; deletion within the policy window |

## 4. Capacity estimates

Shared assumptions from [H01](H01-hybrid-product-search.md): 10M variants,
10,000 peak QPS, 30% response-cache hits, so 7,000 rankings per second at
peak. Average traffic is 4,000 searches per second, so 2,800 rankings per
second. The model reads 110 features per candidate: 50 item static, 10 item
fast, 4 query-item, 16 request-time (BM25, cosine, branch ranks, field
matches, query length) and 30 user. Request-time features arrive in the
`Rank` call; they aren't stored.

| Quantity | Calculation | Result | Design consequence |
|---|---|---|---|
| Candidate rows read | 7,000 × 200 | 1.4M rows/s | Far too many for per-item remote reads |
| Item static features | 10M × 50 × 4 B | 2.0 GB | Fits in every ranker pod |
| Item fast features | 10M × 48 B (10 float32 plus event time and version) | 0.48 GB | Same pods, updated from a stream |
| Item ID to row map | 20M slots × 12 B (load factor 0.5) | 0.24 GB | Dense row ordinals |
| Pod feature memory | 2.0 + 0.48 + 0.24 | 2.72 GB; 4.72 GB while swapping snapshots | 8 GB pods |
| Local read bandwidth | 1.4M × 200 B | 280 MB/s cluster-wide | Trivial for memory |
| Remote reads | User 7,000 × 50% signed in = 3,500; query-item 7,000 × 60% head = 4,200 | 7,700/s; about 5,600/s with a 50% near-cache hit on query-item | Versus 1.4M/s for naive per-item gets |
| User features in Redis | 50M users × about 196 B | 9.8 GB | Pseudonymous keys |
| Query-item features | 1M head queries × 300 items × 12 B, plus overhead | 3.7 GB | One packed value per query |
| Redis total | 9.8 + 3.7 | 13.5 GB | 3 primaries × 4.5 GB, 2 replicas each |
| Ranker CPU | Scoring 1.4M × 5 µs = 7 cores; assembly 7,000 × 0.3 ms = 2.1; RPC 7,000 × 1 ms = 7 | about 16 busy cores | At 40% target, 40 vCPU: 12 pods × 4 vCPU across 3 zones |
| Fast-feature stream | 5,000 updates/s × 64 B | 320 KB/s per pod; 3.84 MB/s for 12 pods | Every pod consumes the whole compacted topic |
| Served-feature log, naive | 2,800 × 48 logged items × 504 B | 67.7 MB/s; 5.85 TB/day | Logs reconstructable data |
| Served-feature log, chosen | 2,800 × (48 × 136 B + 220 B) = 2,800 × 6,748 B | 18.9 MB/s; 1.63 TB/day raw; about 0.33 TB/day at 5× compression; about 29 TB for 90 days | Log only what a snapshot can't reproduce |
| Static snapshots retained | 2 GB × 90 days | 180 GB | Lets training reproduce static features exactly |

The chosen log saves about 3.6× because static item features are identical for
every request that used snapshot `item@2026-12-21`. Logging the snapshot ID is
enough to reproduce them.

## 5. Entities, invariants and data model

**Entities:**

- **Feature view:** a versioned definition, such as `item_fast@v2`. It has an
  entity key, typed features, a transformation, a source, a TTL, a missing
  policy and an owner.
- **Feature row:** `(entity_key, view_version, event_ts, available_ts, values)`.
  `event_ts` is the time the data describes; for a window it's the window's
  end. `available_ts` is when the value became readable online.
- **Snapshot:** an immutable, checksummed file of item static features with an
  ID and a row count.
- **Feature contract:** the list of `view@version.feature` entries, types and
  missing policies a model was trained with.
- **Ranking record:** `ranking_id`, `served_at`, the contract, the snapshot ID,
  logged dynamic values and the missing mask.

**Invariants:**

| ID | Invariant | Enforced by |
|---|---|---|
| F1 | A training value for impression time `t` has `event_ts ≤ t`, `available_ts ≤ t` and `t − event_ts ≤ TTL` | The training join; a property test |
| F2 | The online value per entity and view never goes backwards in `event_ts` | A version-gated writer, as in [H03](H03-near-real-time-indexing.md) |
| F3 | A model serves only if every contract entry resolves with a matching type and missing policy | A load-time contract check that fails closed |
| F4 | Missing is explicit (NaN plus an indicator) and identical online and offline | A shared library and missing-policy field |
| F5 | A value older than its TTL is missing, online and offline | The same age rule on both paths |
| F6 | Every served ranking is reproducible from the log, the snapshot ID and the model ID | The served-feature log |
| F7 | At most one batched read per store per request, bounded by the remaining deadline | The assembler |

**Freshness and TTL per group:**

| Group | Freshness SLO | Missing after (TTL) | Source |
|---|---|---|---|
| Item fast | p99 age 2 min | 30 min | Stream |
| Item static | 36 h | 7 days | Daily batch snapshot |
| Query-item | 36 h | 7 days | Daily batch |
| User | 2 h | 30 days (matches the Redis key TTL) | Hourly batch |
| Request-time | Computed per request | Not applicable | Retrieval and fusion |

F1 and F2 must agree. If the online writer is monotonic in `event_ts`, the
value visible online at time `t` is the row with the largest `event_ts` among
rows already available at `t`. That is exactly what the F1 join selects, so
training sees what serving saw.

**Feature view lifecycle:**

```text
DRAFT -> BACKFILLING -> VALIDATING -> SHADOW (logged, unused) -> ACTIVE
ACTIVE -> DEPRECATED (no model references it) -> RETIRED
VALIDATING or SHADOW -> REJECTED (distribution or skew check failed)
```

A breaking change, such as a new window or normalization, is a new version,
written in parallel until no serving model references the old one.

## 6. API design and contracts

**Ranking call (search service to ranker, gRPC; shown as JSON):**

```json
{
  "request_id": "r-7f3a",
  "deadline_ms_remaining": 28,
  "manifest_id": 42,
  "query": {"norm": "running shoes", "qhash": "q:4b1f9c"},
  "user": {"key": "u:9d2e51", "personalization": true},
  "context": {"store_id": "s-118", "device": "mobile"},
  "candidates": [
    {"item_id": "v123", "bm25": 12.4, "cosine": 0.71, "rrf_rank": 1},
    {"item_id": "v987", "bm25": 0.0, "cosine": 0.83, "rrf_rank": 2}
  ]
}
```

**Response:**

```json
{
  "ranking_id": "rk-20261221-000913",
  "order": ["v987", "v123"],
  "model": "R7",
  "contract": "c12",
  "snapshot": "item@2026-12-21T02:00Z",
  "missing_groups": ["query_item"],
  "degraded": ["qi_timeout"],
  "fallback": "none"
}
```

`fallback` is `none`, `groups_missing` or `fused_order`. The search service
propagates `degraded` to its response so [H08](H08-relevance-evaluation.md)
can exclude or segment those rankings.

**Training join (offline, Python-style signature):**

```text
get_training_features(
    entity_rows,            # (ranking_id or entity keys, impression_ts)
    feature_refs,           # ["item_fast@v2.ctr_1h", ...]
    require_available_by_impression=True,
    prefer_served_log=True) -> DataFrame
```

**Registry:**

```text
register_view(name, version, entity, schema, source, transform, ttl_s,
              missing_policy, owner) -> view_id
register_contract(model_id, [view@version.feature, dtype, missing_policy])
check_contract(model_id, serving_bundle) -> OK or list of mismatches
```

## 7. Storage, schemas and indexes

| Data | Store | Key and layout | Why |
|---|---|---|---|
| Item static features | Immutable snapshot file in object storage, memory-mapped in each ranker pod | Row-major float32, 50 per row, row ordinal from the ID map | No remote reads and no hot keys; off-heap, so the GC doesn't copy 2 GB |
| Item fast features | Compacted Kafka topic `item-fast-features.v2`, applied to an in-pod off-heap array | Key `item_id`; value: 10 floats, `event_ts`, version | Each pod rebuilds from the topic after a restart |
| User features | Redis Cluster | `uf:v3:{user_key}` → packed 30 float32, `event_ts`, `written_at`; TTL 30 days | One get per request |
| Query-item features | Redis Cluster | `qi:v2:{qhash}` → sorted `(item_ordinal int32, 4 float16)` array of up to 300 items | One get per request; binary search per candidate |
| Offline features | Lakehouse tables (Iceberg or BigQuery) | Partitioned by `DATE(event_ts)`, clustered by entity key | Point-in-time joins |
| Served-feature log | Kafka, then lakehouse | Partitioned by `DATE(served_at)`, keyed by `ranking_id` | Exact replay of served values |
| Registry and contracts | Postgres | Primary key `(name, version)` | Small, transactional metadata |

**Offline feature table:**

```text
item_fast_v2(
  item_id STRING, event_ts TIMESTAMP, available_ts TIMESTAMP,
  ctr_1h FLOAT, atc_rate_24h FLOAT, units_1h FLOAT, ...,
  producer_run_id STRING)
PARTITION BY DATE(event_ts)  CLUSTER BY item_id
```

**Served-feature log:**

```text
served_features(
  ranking_id STRING, served_at TIMESTAMP, manifest_id INT, model_id STRING,
  contract_id STRING, snapshot_id STRING, user_values ARRAY<FLOAT>,
  items ARRAY<STRUCT<item_id STRING, pre_rank INT, final_rank INT,
                     dynamic_values ARRAY<FLOAT>, missing_mask INT64,
                     ages_s ARRAY<INT>>>)
PARTITION BY DATE(served_at)  CLUSTER BY ranking_id
```

The query-item value stores item ordinals from the same snapshot generation.
A new ID map gets a new key prefix, so a lookup never mixes ordinal spaces.
That's the same rule as H05's "no mixed vector spaces".

## 8. High-level architecture

![H06 feature store architecture, left to right](../diagrams/h06-feature-store-architecture.png)

[Editable SVG](../diagrams/h06-feature-store-architecture.svg) ·
[text companion](../diagrams/text-diagrams.md#h06-feature-store-architecture)

Three lanes, left to right:

1. **Feature production (blue):** click, cart and order events feed Kafka
   Streams aggregators that emit version-gated rows to the compacted
   `item-fast-features` topic. They also write to the offline store with
   `available_ts`. Daily batch jobs compute static, user and query-item
   features into the offline store. A snapshot builder validates and
   publishes item snapshots, and a loader writes user and query-item values
   to Redis.
2. **Online serving (green):** the search service calls the ranker with 200
   candidates. The ranker's feature assembler reads static and fast item rows
   locally and makes one Redis read each for user and query-item features. It
   scores with the GBDT and returns the order. It also publishes the served
   record to the log asynchronously.
3. **Training and governance (amber):** the registry stores views and
   contracts. The training join uses the served log, or the point-in-time
   join for features not yet logged. The skew monitor recomputes a sample of
   served values offline. Models move into a serving manifest through
   [H05](H05-zero-downtime-migration.md) and [H08](H08-relevance-evaluation.md).

## 9. Component responsibilities

| Component | Responsibility | Key decision |
|---|---|---|
| Stream aggregator | 1-minute hopping windows of clicks, carts and orders per item | Emits rows keyed by window end; drops a row older than the stored one |
| Batch jobs | Daily static and query-item features; hourly user features | One declarative definition compiled to batch and stream |
| Snapshot builder | Builds the row-major file and ID map; computes checksum, row count and per-feature statistics | Refuses to publish on a failed check |
| Redis loader | Bulk-loads user and query-item values under a new key prefix, then flips a pointer | Never half-updates a prefix |
| Feature assembler | Builds the 200 × 110 matrix with the missing mask | One read per store; deadline-aware |
| Near-cache | Per-pod cache of query-item values, 60-second TTL, single-flight | Absorbs hot head queries |
| Ranker | Loads model and contract; scores; picks a fallback | Fails closed on a contract mismatch |
| Served-feature logger | Async, bounded queue to Kafka | Drops a log record before it blocks a response, and counts the drop |
| Training join | Builds labeled rows (labels from [H08](H08-relevance-evaluation.md)) | Prefers logged values; otherwise F1 |
| Skew monitor | Recomputes 1% of served values offline | Blocks promotion above 0.5% mismatch |
| Registry | Views, versions, owners, contracts | Breaking changes need a new version |

## 10. Critical request sequence

![H06 ranking and training sequence, left to right](../diagrams/h06-feature-store-sequence.png)

[Editable SVG](../diagrams/h06-feature-store-sequence.svg) ·
[text companion](../diagrams/text-diagrams.md#h06-feature-store-sequence)

**Sequence A: a normal ranking (typical 8 ms; p99 about 12 ms).**

| Step | Time (ms) | Action |
|---|---|---|
| 1 | 0 | The search service calls `Rank` with 200 candidates and 28 ms remaining |
| 2 | 0.3 | The assembler maps item IDs to ordinals and reads static and fast rows locally |
| 3 | 0.3-6 | In parallel: get `uf:v3:u:9d2e51` and the near-cache or Redis get of `qi:v2:q:4b1f9c`; timeout min(8, remaining − 10) ms; hedge to a replica at 3 ms |
| 4 | 6.5 | Fill the 200 × 110 matrix; compute ages; set NaN and the mask where a value is missing or older than its TTL |
| 5 | 7.5 | The GBDT scores 200 rows in about 1 ms |
| 6 | 8 | Return the order with `ranking_id`, `snapshot` and `missing_groups` |
| 7 | after | Publish the served record to Kafka asynchronously |

**Sequence B: query-item store slow and fast features stale.**

1. The query-item get exceeds its timeout. The assembler marks that group
   missing. It doesn't retry, because the deadline is short.
2. The stream aggregator lags by 40 minutes. `ctr_1h` ages exceed the
   30-minute TTL, so they become NaN with the indicator set.
3. The model scores anyway. It was trained with 5% group dropout, so these
   rows are in distribution. The response returns
   `fallback: groups_missing` and `degraded: ["qi_timeout", "fast_stale"]`.
4. If the ranker can't score at all (the model failed to load, the static
   snapshot is older than its TTL, or fewer than 5 ms remain), the search
   service uses `fused_order` ([H01](H01-hybrid-product-search.md)).

**Sequence C: building a training row.**

1. [H08](H08-relevance-evaluation.md) joins impressions to clicks and carts by
   `ranking_id`, producing labels.
2. For features already in the contract, the join reads logged values and
   rebuilds static ones from the logged snapshot ID.
3. For a new feature that was never served, it uses the F1 point-in-time join.

A worked F1 example for `rating_avg` of item `v123` (all times UTC, 21 Dec):

| Row | event_ts | available_ts | Value |
|---|---|---|---|
| r1 | 10:00 | 10:05 | 4.1 |
| r2 | 11:00 | 11:02 | 4.3 |
| r3 (late backfill) | 10:30 | 22 Dec 09:00 | 3.2 |

- For an impression at 10:45, an event-time-only join picks r3 (10:30), a
  value that didn't exist until the next day. That is leakage. F1 picks r1,
  4.1, which is what serving showed.
- For an impression at 11:01, an event-time-only join picks r2. Its
  `available_ts` of 11:02 is after the impression, so F1 again picks r1.

```python
def as_of_value(rows, impression_ts, ttl_s):
    """rows: (event_ts, available_ts, value) for one entity and feature."""
    eligible = [row for row in rows
                if row[0] <= impression_ts and row[1] <= impression_ts]
    if not eligible:
        return None
    event_ts, _, value = max(eligible, key=lambda row: (row[0], row[1]))
    if impression_ts - event_ts > ttl_s:
        return None
    return value
```

`None` becomes NaN plus the missing indicator, exactly as serving does (F4).

## 11. Scaling, partitioning, hot keys and regions

- **Item features have no hot keys.** Every pod holds all 10M rows, so a
  doorbuster item is just a memory read. The cost is 2.72 GB per pod and a
  daily 2 GB download per pod.
- **Query-item hot keys.** After a response-cache loss
  ([H04](H04-distributed-serving.md) sequence C), one popular query can hit a
  single Redis key at thousands of reads per second. Defenses, in order:
  - the per-pod near-cache with 60-second TTL (query-item data changes daily)
  - single-flight, so one pod sends at most one in-flight get per key
  - replica reads
  - With 12 pods, the worst case is about 12 gets per minute per key.
- **User keys** are naturally spread. A bot hammering with one account is
  rate-limited at the gateway.
- **Streaming skew:** an item with 50,000 click events per second would make
  one Kafka partition hot. Event-collector pods pre-aggregate per item per
  second before producing, so one item contributes at most one record per
  collector per second (60 per second with 60 collectors).
- **Scaling:** rankers scale on CPU; Redis scales by adding primaries; the
  snapshot size grows linearly with the catalog. At about 50M variants (10 GB
  of static features), shard the snapshot by `parent_id` to match retrieval
  ([H01](H01-hybrid-product-search.md)) and send each candidate block to its
  owner, or move static features to a remote store.
- **Regions:** each region has its own rankers, snapshots and Redis. Batch
  outputs are published to both. Fast features aggregate the global event
  stream mirrored into each region, so either region can compute them alone.
  User features are rebuilt per region from the offline store and don't need
  synchronous cross-region writes.

## 12. Caching, queues, retries, backpressure and DLQs

| Mechanism | Design |
|---|---|
| Near-cache | Query-item only, 60 s TTL, keyed with the view version and ID-map generation; never caches user features across users |
| Redis reads | No retries inside the ranking slice; one hedge after 3 ms to a replica, because reads are idempotent |
| Snapshot swap | Double-buffered: load, verify checksum, row count and statistics, then atomically swap the reference; 25% of pods at a time |
| Stream writes | Version-gated by `event_ts`; duplicates are idempotent; replays are safe |
| Served-feature log | Bounded in-memory queue; on overflow, drop and count rather than block serving |
| Batch loads | New key prefix per run, then a pointer flip; failed runs go to a DLQ table with the run ID |
| Bad rows | A row failing type or range validation goes to a DLQ topic with its producer run; the old value keeps serving |

## 13. Bottlenecks and failure scenarios

| Failure | Detection | Response |
|---|---|---|
| Redis primary fails | Errors, failover alert | A few seconds of missing user and query-item groups; model scores with groups missing |
| Whole Redis cluster down | Breaker opens | Both groups missing for every request; quality dips but search works; alert |
| Stream aggregator lags | Consumer lag ([T05](../../questions/T05-consumer-lag.md)), feature age | Values past their TTL become missing; scale or fix the aggregator |
| Corrupt snapshot | Checksum, row count or statistics check fails | Keep the old snapshot; age alert at 36 h; at the 7-day TTL the ranker stops scoring and the search service uses `fused_order` |
| Bug writes all zeros | Distribution checks at publish (null rate, PSI against yesterday) | Block publish; if it already shipped, kill-switch the group to missing and repoint the snapshot |
| Training leakage | Offline gain far above online; an audit finds `available_ts > t` | Rebuild the dataset with F1; retrain; add the audit to CI |
| Contract mismatch | Load-time check | Refuse the model; the old model keeps serving |
| Snapshot download storm | Object-store throttling | Stagger 25% of pods; 2 GB at 200 MB/s is 10 s per pod |
| Ranker GC pauses | p99 spikes | Off-heap features, small heaps, ZGC or tuned G1 |
| Feature fetch too slow | p99 near 8 ms | Breaker per store; investigate hot keys |

## 14. Replication, consistency, availability and recovery

- **Consistency model:** features are derived and advisory. Bounded
  staleness (TTL) is the contract, not read-your-writes.
- **Online store recovery:** rebuild Redis from the offline store in about
  `13.5 GB / 200 MB/s ≈ 68 s` of bulk load per region, plus validation.
  Fast features rebuild from the compacted topic in seconds.
- **RPO:** zero for definitions and the offline store (it's the source of
  truth); fast-feature windows replay from Kafka within its retention.
- **RTO:** ranking degrades immediately and fully recovers within minutes.
- **Region loss:** the surviving region already has its own snapshots, Redis
  and aggregators; it's sized for the full load per [H04](H04-distributed-serving.md).
- **Log loss:** a dropped served-log record loses a training row, not a
  user-visible result. The drop rate is a metric with an alert above 0.1%.

## 15. Trade-offs, alternatives and future evolution

| Choice | Alternative | Why this choice |
|---|---|---|
| Item features in each pod | A remote KV for all features | Removes 1.4M remote reads per second and all item hot keys; costs memory and a daily download |
| Log served values | Point-in-time join only | Exact parity for existing features; the join is still needed for new ones |
| Log dynamic values plus snapshot ID | Log every value | 3.6× less storage with the same reproducibility |
| NaN plus indicators | Default constants | Zero means "bad"; GBDTs learn a missing direction |
| Group dropout in training | Separate fallback models | One model handles partial outages in distribution |
| Redis | Aerospike, ScyllaDB, Bigtable or DynamoDB | 13.5 GB fits in memory; reconsider above about 200 GB |
| Homegrown library | An open-source or managed feature store | Evaluate against the 8 ms p99 and JVM integration; adopt its registry and joins if it meets them |

**Evolution:** add session features computed from the last N clicks in the
request path; shard the snapshot by `parent_id` at about 50M variants; move to
a neural ranker on a GPU tier once GBDT gains plateau, keeping the same
contracts and fallbacks.

## Cross-cutting concerns

- **Security and privacy:** user keys are salted pseudonyms; no raw PII is
  stored or logged. Deletion removes the Redis key and excludes the user from
  future training sets. Opt-out forces the user group to missing, which the
  model already handles.
- **Idempotency:** stream rows are version-gated; batch loads use new
  prefixes; log records are keyed by `ranking_id` and deduplicated downstream.
- **Observability:** feature age by group, missing rate by feature, skew
  rate, PSI drift, fetch p99, near-cache hit rate, fallback rate and log drop
  rate.
- **Testing:**
  - Property tests that F1 never returns a row with `available_ts > t`.
  - Contract tests between registry and model.
  - Replay tests that rebuild a served ranking exactly from the log.
  - Load tests at 7,000 rankings per second.
  - Chaos tests that kill a Redis primary or delay the aggregator.
- **Deployment:** models and contracts ship inside the [H05](H05-zero-downtime-migration.md)
  manifest; snapshots are data and roll forward daily, with rollback by
  repointing to the previous snapshot ID.
- **Cost drivers:** ranker memory, Redis memory and about 29 TB of logs over
  90 days.

## Interviewer follow-ups

1. **How do you prove there's no leakage?** Enforce F1 in the join, then
   audit a sample of training rows: each value's `available_ts` must be at or
   before its impression. Compare offline gains with an online A/B; a large
   offline-only gain is a leakage signal. Prefer logged values whenever they
   exist.
2. **Why not compute features from the search index?** The index serves
   retrieval and changes with the [H05](H05-zero-downtime-migration.md)
   generation. Ranking features have different freshness and lifecycle, and
   coupling them makes every model change an index migration.
3. **A feature is skewed on 0.3% of values. Do you care?** Look at the model's
   sensitivity, not just the rate. A 0.3% skew on the top-gain feature can
   move NDCG; on a minor feature it may not. Block promotion if the offline
   replay of served vectors changes rankings materially.
4. **How do you add a new feature end to end?** Register a new view version,
   backfill with F1, validate distributions, ship it to SHADOW so it's logged,
   train with the logged values once enough exist, then A/B in
   [H08](H08-relevance-evaluation.md).
5. **What happens when a ranker pod restarts?** It memory-maps the current
   snapshot (page cache makes this fast), replays the compacted fast topic,
   passes a readiness check and only then takes traffic.
6. **What about new items with no history?** Their CTR is missing, not zero.
   Category-level priors and an item-age feature let the model rank them
   sensibly. [H08](H08-relevance-evaluation.md) can reserve exploration slots.
7. **The whole Redis cluster is down. What do users see?** Search still
   works; ranking uses item features only and may look less personalized.
   The breaker prevents timeouts from consuming the budget.
8. **How do you delete a user's data?** Delete the online key, add the user to
   the training exclusion list, and expire logs within the retention policy.
   Legal timelines come from the privacy team, not this design.

## Two-minute spoken close

> "I treat the feature store as two problems: a fast read path and a
> trustworthy training path. On the read path, all item features live in each
> ranker pod: 2 GB static plus fast features from a compacted Kafka topic. So
> 1.4 million candidate reads per second become memory reads with no hot keys.
> User and query-item features need one Redis read each per request, with a
> near-cache, single-flight, an 8 millisecond timeout and a replica hedge.
>
> On the training path, every value carries both an event time and an
> availability time. A training row for an impression at t may only use values
> with both at or before t, and within the TTL. The online writer is
> monotonic, so that is exactly what serving saw. Where we can, we log the
> served values and the snapshot ID, which removes skew for existing features.
>
> Missing is never zero. It's NaN plus an indicator, trained with group
> dropout, so a slow store degrades quality, not availability. If the ranker
> can't run, we fall back to the fused order. Models declare feature
> contracts, fail closed on a mismatch, and ship through the same versioned
> manifest as the index."
