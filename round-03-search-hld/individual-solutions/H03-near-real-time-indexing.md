# H03. Near-real-time indexing: independent catalog, price and inventory streams

> **Provenance:** ENGINEERING SYNTHESIS. **Practice only**: this is not a
> reported Target interview question. It was chosen from your relayed recruiter
> guidance ([R3-S01](../sources.md#user-supplied-and-role-evidence)) and the
> role's Kafka Streams, incremental-correctness and minimal-downtime
> requirements ([R3-S02](../sources.md#user-supplied-and-role-evidence)).
>
> - **Adjacent report:** an SDE2 report, with an approximate date and not for
>   Lead Search, describes a Round 3 discussion of consumer lag rising under
>   increased event throughput
>   ([R3-S07](../sources.md#undated-or-approximately-dated-reports)). Section
>   13 and follow-up 5 answer that theme. It does not show this prompt was asked.
> - **Dates:** no date asked (original practice).
> - **Supplemental knowledge:** Kafka and Elasticsearch behavior described here
>   is general engineering knowledge; verify it against the versions you run.
> - **Assumptions:** every rate and size is an interview assumption.

**Practice prompt:** catalog, price, inventory and policy data come from
independent authoritative systems. Keep a search index fresh within seconds,
correct under duplicate, late and out-of-order events, deletes, crashes and
replays, and rebuildable without downtime.

## Prerequisites

Have these ready before the 60-minute route. They are background, not
dependencies: the answer below stands alone. Do the self-check first and open a
link only for a question you can't answer in about a minute.

| Prerequisite | Type | Why this answer needs it |
|---|---|---|
| [H01 Hybrid product search](H01-hybrid-product-search.md) | Earlier answer | The searchable document and eligibility fields this pipeline keeps fresh |
| [C7 Kafka ordering, offsets and transactions](../concepts.md#c7-kafka-ordering-offsets-and-transactions) | Concept | Per-partition order, keying by item ID, and where exactly-once stops |
| [C6 Refresh, flush and segment merges](../concepts.md#c6-refresh-flush-and-segment-merges) | Concept | When an index write becomes searchable, and what frequent updates cost |
| [T03 Crash after indexing, before commit](../../questions/T03-kafka-correctness.md) | Refresher | Replay after an external sink write, with versions and tombstones |
| [T04 Kafka Streams, joins, windows and late events](../../questions/T04-kafka-streams.md) | Refresher | Stream-table joins, state stores and late events |
| [T05 Consumer lag during a sale](../../questions/T05-consumer-lag.md) | Refresher | Lag arithmetic and why more consumers may not help |
| [D01 Malformed input and stale indexing updates](../../questions/D01-ingestion-review.md) | Refresher | A code-level review of the same stale-update risk |

**Hands-on:** from the repo root, run `python3 -m practice.demo search-hld`. The
`gate:` line replays this answer's nine out-of-order events through the version
gate ([what each line shows](../../practice/README.md)).

**Self-check**

1. Kafka orders events within a partition. What do you key by, and what order
   does that still not give you across catalog, price and inventory?
   ([C7](../concepts.md#c7-kafka-ordering-offsets-and-transactions))
2. A consumer writes to the index and crashes before committing its offset.
   What happens on restart, and why is it harmless?
   ([T03](../../questions/T03-kafka-correctness.md),
   [C7](../concepts.md#c7-kafka-ordering-offsets-and-transactions))
3. After a successful index write, what decides when search can see it?
   ([C6](../concepts.md#c6-refresh-flush-and-segment-merges))

## 60-minute interview route

| Minutes | Sections | Conversation |
|---|---|---|
| 0-5 | 1 | Authorities, freshness per field, delete semantics, version sources |
| 5-12 | 2-4 | Requirements, SLOs, event rates, storage and state math |
| 12-20 | 5-7 | Envelope, per-authority version gates, state stores, topics and index fields |
| 20-35 | 8-10 | Architecture; the normal, out-of-order and crash-replay sequences |
| 35-48 | 11-13 | Partitioning, priority lanes, lag diagnosis, DLQs, tombstones and resurrection |
| 48-55 | 14-15 | Consistency, epochs, reconciliation, rebuilds, alternatives |
| 55-60 | Close | Follow-ups and the two-minute summary |

## 1. Clarifying questions

| Question | Why it matters | Assumption if unanswered |
|---|---|---|
| Who owns each field? | Each owner needs its own version space | Catalog (content, attributes), pricing (price, promotions), inventory (per store and online stock), policy (recall, region, age gates) |
| Does each authority give a monotonic version per key? | Ordering must not depend on arrival or clocks | Yes: a row version or outbox sequence per key; inventory per (variant, store) |
| Are per-key sequences contiguous? | Enables gap detection | Inventory yes; catalog and price only monotonic |
| What freshness is required? | Drives batching and lanes | Policy p99 ≤ 10 s, inventory ≤ 30 s, price ≤ 60 s, catalog ≤ 5 min |
| What does a delete mean? | Tombstones must win over late updates | Catalog delete removes the variant from search; re-listing gets a higher version |
| How are events produced? | Dual writes lose events | Transactional outbox plus CDC in each authority |
| Can the index be stale? | Sets the consistency contract | Yes, it's advisory. Checkout revalidates price and stock |

## 2. Functional requirements

1. Consume each authority's stream independently and apply an update only if
   its version is newer than the last applied version **for that authority and
   key**.
2. Combine the latest catalog, price, availability and policy state into one
   projected search document per variant.
3. Hide a variant until its catalog record exists, isn't deleted and passes
   policy. Price or inventory that arrives first is held invisibly.
4. Make deletes dominant: a catalog tombstone hides the variant whatever other
   streams later deliver, until a higher catalog version re-lists it.
5. Write to the search engine with conditional versions, so duplicates and
   replays are no-ops and older writes can't overwrite newer ones.
6. Publish availability deltas for the per-store bitmaps
   ([H02](H02-filtered-vector-retrieval.md)) without reindexing documents.
7. Detect gaps, quarantine poison events, reconcile against authority snapshots
   and repair through the same pipeline.
8. Rebuild the projection or the index without serving downtime
   ([H05](H05-zero-downtime-migration.md)).

## 3. Nonfunctional requirements and SLOs

| Property | Target (assumption) |
|---|---|
| Freshness, event committed to searchable, p99 | Policy 10 s, inventory 30 s, price 60 s, catalog 5 min |
| Correctness | No older version overwrites a newer one; no deleted variant reappears from a late event |
| Durability | `acks=all`, RF 3, `min.insync.replicas=2`; nothing acknowledged is lost |
| Recovery | Projector failover < 1 min with standby replicas; full rebuild via [H05](H05-zero-downtime-migration.md) |
| Drift | Reconciliation mismatch < 0.01% of keys per day, each repaired within 1 h |
| Isolation | A catalog backfill can't push inventory freshness past its SLO |

### Freshness budget for an inventory flip (typical path)

| Step | Budget |
|---|---|
| Outbox → Kafka (CDC poll, `acks=all`) | ≤ 1 s |
| Projector processing and EOS commit (`commit.interval.ms` 100 ms) | ≤ 0.5 s |
| Writer batching (500 ms or 1,000 docs) and bulk p99 | ≤ 2 s |
| Engine refresh interval | 1 s |
| **Typical total** | **about 4 s**, leaving 26 s of headroom for bursts and lag |

## 4. Capacity estimates

**Assumptions:** 10M variants, 2,000 stores, about 200M in-stock
(variant, store) pairs, 7-day replay retention and RF 3.

| Stream | Average/s | Peak/s | Event size | 7 days × RF 3 |
|---|---|---|---|---|
| Inventory | 5,000 | 20,000 | 500 B | 5,000 × 86,400 × 7 × 500 B × 3 = **4.536 TB** |
| Price | 2,000 | 20,000 (sale start) | 500 B | 2,000 × 86,400 × 7 × 500 B × 3 = **1.8144 TB** |
| Catalog | 200 | 1,000 | 10 KB | 200 × 86,400 × 7 × 10 KB × 3 = **3.6288 TB** |
| Policy | 5 | 500 (recall wave) | 1 KB | Negligible |
| **Total** | | | | **≈ 9.98 TB** |

| Quantity | Calculation | Result |
|---|---|---|
| Partitions | 48 per input topic, co-partitioned by `variant_id` | Peak inventory 20,000 / 48 ≈ 417 events/s per partition |
| Projector instances | 12 instances × 4 stream threads | 48 active tasks plus 48 standbys |
| Catalog state | 10M × 5 KB | 50 GB |
| Price state | 10M × 100 B | 1 GB |
| Inventory state | 200M pairs × 80 B (RocksDB key, value, overhead) | 16 GB |
| Projection metadata | 10M × 100 B | 1 GB |
| **Total state** | 50 + 1 + 16 + 1 | **68 GB**, about 1.42 GB per partition |
| Per instance | 4 active + 4 standby partitions × 1.42 GB | about 11.3 GB of local SSD |
| Changelog topics (compacted) | 68 GB × RF 3 | about 204 GB |
| Restore without a standby | 4 × 1.42 GB = 5.7 GB at about 100 MB/s | about 57 s; with a standby, seconds |
| Projected document writes | Catalog 200 + price 2,000 + online-stock flips 500 (10% of inventory events) | about 2,700/s; per primary shard 2,700 / 8 ≈ 338/s |
| Projected write bytes | 2,700 × 5 KB | about 13.5 MB/s, plus replica indexing |
| Availability deltas | Store-level in-stock flips, assume 20% of inventory events | about 1,000/s to bitmap builders |

**Design consequence:** raw inventory changes run at 5,000/s, but only about 500
change the document. Keeping per-store stock out of the Lucene document, in
bitmaps, avoids rewriting a 5 KB document for every quantity change.

## 5. Entities, invariants and data model

**Event envelope (every authority):**

```json
{
  "authority": "inventory",
  "key": {"variant_id": "V123", "store_id": "S042"},
  "epoch": 3,
  "version": 918273,
  "event_time": "2026-12-21T10:15:02.120Z",
  "op": "upsert",
  "payload": {"on_hand": 4, "reserved": 1},
  "schema_version": 2
}
```

**Versions are compared lexicographically as `(epoch, version)`, and only
within one authority and key.** An authority bumps its epoch after restoring
from backup or resetting a sequence, so its new versions still compare as
newer.

| Entity | Key | State kept by the projector |
|---|---|---|
| Catalog state | `variant_id` | `(epoch, version)`, `deleted`, `deleted_at`, content fields |
| Price state | `variant_id` | `(epoch, version)`, `price_minor`, currency, promotion |
| Inventory state | `(variant_id, store_id)` | `(epoch, version)`, `on_hand`, `reserved`, `in_stock` |
| Policy state | `variant_id` | `(epoch, version)`, `recalled`, region and age flags |
| Projection state | `variant_id` | `projection_epoch`, `projection_seq`, `last_hash`, `visible` |

**Invariants:**

- **N1, per-authority monotonicity:** a field group changes only when a strictly
  newer `(epoch, version)` for the same authority and key arrives. Equal means
  duplicate; lower means late. Both are no-ops.
- **N2, no cross-authority ordering:** arrival order between streams never
  matters. A price event is never compared with a catalog version.
- **N3, visibility:** `visible = catalog exists ∧ ¬deleted ∧ policy allows`.
  Price or inventory without catalog is held, not shown.
- **N4, tombstone dominance:** a catalog tombstone hides the variant against
  any later event from any stream, until a higher catalog version arrives.
  Tombstones are retained longer than the maximum replay horizon.
- **N5, sink monotonicity:** the engine accepts a write only if its projection
  version is at least the stored one. Equal is an idempotent overwrite.
- **N6, commit after durability:** the writer commits a source offset only
  after every write at or below that offset is durable in the engine or the DLQ.

**Projection state machine per variant:**

```text
ABSENT --price/inventory--> HELD (invisible, TTL 7 d)
ABSENT/HELD --catalog upsert, policy ok--> VISIBLE
VISIBLE --policy blocks--> SUPPRESSED --policy clears--> VISIBLE
VISIBLE/SUPPRESSED/HELD --catalog delete--> TOMBSTONED (retained 30 d)
TOMBSTONED --higher catalog upsert--> VISIBLE
```

## 6. API design and contracts

**Projection record** on `search.projection.v1`, which is compacted and keyed by
`variant_id`:

```json
{
  "variant_id": "V123",
  "projection_epoch": 7,
  "projection_seq": 4411,
  "visible": true,
  "source_versions": {"catalog": [2, 88], "price": [1, 5120], "policy": [1, 3]},
  "doc": {"title": "...", "price_minor": 449900, "online_in_stock": true}
}
```

A delete is a record with `"visible": false` and no `doc`; the writer turns it
into a versioned delete or a soft-delete document (section 13).

**Sink write contract (Elasticsearch-style, for illustration):**

```text
PUT /products_g7/_doc/V123?version=<encoded>&version_type=external_gte
encoded = projection_epoch × 2^40 + projection_seq     (a positive 63-bit long)

200/201  -> applied
409      -> stored version is newer: success, no-op (late or zombie write)
429/503  -> retry with backoff and jitter; pause the partition
400      -> DLQ with the record and error, then advance
```

**Availability delta** on `search.availability.v1`, keyed by `variant_id`:

```json
{"variant_id": "V123", "store_id": "S042", "in_stock": true, "inv_version": [3, 918273]}
```

**Operational APIs:**

- `POST /reconcile/{authority}?bucket=...` starts a hash-diff for a bucket range.
- `POST /repair` publishes authoritative current versions for listed keys into
  `repair.v1`, which the projector consumes like any other stream.
- `GET /freshness` returns the watermark per authority and partition.

## 7. Storage, schemas and indexes

**Kafka topics:**

| Topic | Partitions | Policy | Notes |
|---|---|---|---|
| `catalog.v1`, `price.v1`, `inventory.v1`, `policy.v1` | 48 each, same partitioner | delete, 7 days | Co-partitioned by `variant_id`, so one task owns a variant across all streams |
| `repair.v1` | 48 | delete, 7 days | Reconciliation output |
| `search.projection.v1` | 48 | compact; `delete.retention.ms` = 7 days | Writer input; compaction keeps the latest doc per variant |
| `search.availability.v1` | 48 | delete, 3 days | Bitmap builder input |
| `dlq.*` | 6 | delete, 30 days | Poison events with original bytes, error and offset |
| Changelogs | 48 | compact | Kafka Streams state backups |

**Why variant_id, not store_id, as the key:** a store's full inventory resync
(100k variants) spreads across all 48 partitions instead of overloading one.

**State stores:** RocksDB per task, backed by compacted changelogs, with one
standby replica per task.

**Engine fields** (H01's mapping plus):

| Field | Type | Purpose |
|---|---|---|
| `projection_epoch`, `projection_seq` | long, doc values | Diagnostics and reconciliation |
| `catalog_version`, `price_version`, `inventory_version` | long | Show which source state a document reflects |
| `deleted` | boolean | Soft-delete tombstone document, filtered by the mandatory eligibility clause |
| `availability_ordinal` | int, doc values | Stable ordinal joining documents to the per-store bitmaps |

## 8. High-level architecture

![Near-real-time indexing architecture, left to right](../diagrams/h03-nrt-indexing-architecture.png)

[Editable SVG](../diagrams/h03-nrt-indexing-architecture.svg) ·
[text companion](../diagrams/text-diagrams.md#h03-nrt-indexing-architecture)

- **Authorities (left):** catalog, pricing, inventory and policy services write
  their own databases and a transactional outbox. CDC publishes the outbox to
  the four co-partitioned topics.
- **Kafka Streams projector (centre):** one task per partition.
  - Per-authority version gates feed state stores.
  - A merge step builds the projected document, emitting only when its hash
    changes.
  - `processing.guarantee=exactly_once_v2` makes input offsets, state changes
    and outputs commit atomically.
- **Sinks (right):**
  - Index writers read `search.projection.v1` with `read_committed`, then write
    bulk requests with external versions.
  - Bitmap builders read `search.availability.v1`.
  - The serving index and bitmaps feed H01 and H02.
- **Operations (bottom):** lag and freshness monitors, DLQs with a replay tool,
  and reconciliation that diffs authority snapshots against the index and
  publishes repairs back into the projector.

## 9. Component responsibilities

| Component | Responsibility | Failure handling |
|---|---|---|
| Outbox + CDC | Atomic state change and event in each authority; no dual writes | CDC restarts from its recorded log position; duplicates are harmless under N1 |
| Version gate (per authority) | Compare `(epoch, version)` with stored state; drop duplicates and late events with metrics | Gap in a contiguous sequence: mark the key suspect and request repair |
| Merge processor | Apply N3 and N4, build the doc, hash it, bump `projection_seq` on change | Held keys expire after 7 days with an "orphan" metric |
| Projection topic | Ordered, compacted hand-off to sinks; decouples engine back-pressure from the projector | Engine down: the projector keeps running, the writer lags |
| Index writer | Bulk external-versioned writes; per-partition commit watermark over contiguous completed offsets | 409 is success; 429/503 back off and pause; 400 goes to DLQ |
| Bitmap builder | Apply availability deltas to per-store bitmaps; publish snapshots with watermarks | Version-gated per (variant, store), so replay is safe |
| Reconciler | Bucketed hash diff of authority snapshots vs. index; emits repairs | Never writes the index directly, so N1 and N5 still apply |
| DLQ tooling | Inspect, fix and re-publish poison events at their original version | Re-publish goes through the gates, so it can't regress state |

## 10. Critical request sequence

![Near-real-time indexing sequence, left to right](../diagrams/h03-nrt-indexing-sequence.png)

[Editable SVG](../diagrams/h03-nrt-indexing-sequence.svg) ·
[text companion](../diagrams/text-diagrams.md#h03-nrt-indexing-sequence)

### A. Independent streams arriving out of order (variant V123)

| Step | Event arrives | Gate decision | Projection |
|---|---|---|---|
| 1 | Inventory S042 `(3, 918273)` in stock | New for (V123, S042): apply | No catalog yet: **HELD**, nothing emitted |
| 2 | Price `(1, 5120)` INR 4,499 | New: apply | Still HELD |
| 3 | Catalog `(2, 88)` create | New: apply | **VISIBLE**: emit seq 1 with current price and stock |
| 4 | Catalog `(2, 90)` title fix | New: apply | Emit seq 2 |
| 5 | Delayed catalog `(2, 89)` | Older than 90: drop, `late_events++` | No emit |
| 6 | Duplicate price `(1, 5120)` | Equal: drop, `duplicates++` | No emit |
| 7 | Catalog `(2, 91)` delete | New: apply, tombstone | **TOMBSTONED**: emit delete, seq 3 |
| 8 | Late inventory `(3, 918300)` | New for inventory: apply | Tombstone dominates: no emit |
| 9 | Re-list catalog `(2, 95)` | New: apply | VISIBLE again: emit seq 4 with stock from step 8 |

The inventory update in step 1 arrived before its product record and was
neither lost nor shown early. The older catalog event in step 5 couldn't roll
back the title.

### B. Crash after the sink write, before the offset commit

1. The writer reads projection offset 1,000 (V123, seq 2) and bulk-writes it.
   The engine stores version `7 × 2^40 + 2`.
2. The writer crashes before committing offset 1,001.
3. A new writer is assigned the partition and resumes from the last committed
   offset, 1,000.
4. It rewrites seq 2. `external_gte` with an equal version overwrites
   identically, so the operation is idempotent.
5. Meanwhile the old writer wakes from a long GC pause and sends seq 1 for V123.
   The engine returns 409, because the stored version is newer. Nothing regresses.
6. The new writer advances its commit watermark only over contiguous offsets
   whose writes are durable.

**Why EOS isn't enough:** `exactly_once_v2` covers Kafka-to-Kafka. The engine
isn't in the Kafka transaction, so the sink is at-least-once and correctness
comes from idempotent, version-conditional writes. Together they give
effectively-once state, not exactly-once delivery.

### C. Projector crash mid-transaction

The transaction aborts. `read_committed` writers never see its outputs. The
task restores state from its changelog, or takes over from a standby, and
reprocesses from the last committed input offset. The outputs are identical
because the gates and merge are deterministic.

## 11. Scaling, partitioning, hot keys and regions

- **Co-partitioning:** all input topics have 48 partitions and the same
  partitioner, so one task sees every stream for a variant and the merge needs
  no remote lookups.
- **Adding partitions:** this changes key-to-partition mapping and breaks
  co-partitioning and per-key order. Instead, create `*.v2` topics with more
  partitions, run a second projector into a new index generation, and cut over
  as in [H05](H05-zero-downtime-migration.md).
- **Scale-out:** up to 48 tasks per sub-topology. Beyond that, partitions must
  grow through the migration above.
- **Hot keys:** a flash-sale item can decrement stock 100 times a second.
  - Quantity changes that don't flip availability don't emit, which naturally
    coalesces them.
  - The writer also coalesces within a batch: the last version per key wins.
- **Priority lanes:** inventory flips, price and policy go to a fast writer
  pool; catalog backfills go to a throttled bulk pool.
  - Two writers may then write the same document out of order.
  - That's safe because N5 rejects the older version.
- **Regions:** source topics are replicated to each region with MirrorMaker 2
  or cluster linking. Each region runs its own projector and writers against
  its own index.
  - Inputs and logic are deterministic, so regions converge to the same
    documents.
  - Offsets differ between clusters, which is why correctness relies on
    versions rather than offsets.

## 12. Caching, queues, retries, backpressure and DLQs

| Concern | Policy |
|---|---|
| Engine back-pressure (429, rejected bulk) | Exponential backoff with jitter (100 ms → 10 s cap). AIMD on bulk concurrency. `consumer.pause()` on the partition; lag grows but nothing is lost |
| Bulk sizing | 5 MB or 1,000 docs or 500 ms, whichever first; up to 4 in flight per partition |
| Partial bulk failure | Retry only failed items; the commit watermark stays below the lowest incomplete offset |
| Poison input | Schema or validation failure → `dlq.<authority>` in the same EOS transaction, then skip |
| Non-retryable sink error | Mapping conflict → `dlq.index-writer`; advance only after the DLQ write is durable (N6) |
| DLQ replay | Fix, then re-publish at the original version; the gates make replay idempotent |
| Caches | Serving caches carry index generation and freshness buckets (H01); no cache sits inside the write path |
| Rebalances | Static membership and cooperative rebalancing to avoid stop-the-world pauses; `max.poll.interval.ms` sized to the worst bulk retry |

## 13. Bottlenecks and failure scenarios

| Failure | Detection | Response |
|---|---|---|
| Consumer lag rising under higher throughput | Per-partition lag, records/s, process latency, bulk p99, 429 rate | See the lag runbook below |
| Writer crash after write, before commit | Rebalance | Replay is idempotent (sequence B) |
| Zombie writer after rebalance | 409 rate | Version check rejects it |
| Projector state corrupt | Restore failure, checksum | Wipe the task state; restore from changelog or standby |
| Late update after delete resurrects a document | Reconciliation finds `deleted` in source but visible in index | Projector tombstones (N4) stop it upstream. In the engine, use soft-delete documents, because Elasticsearch retains versions of hard-deleted documents only for `index.gc_deletes` (60 s by default). Purge soft deletes after 7 days |
| Compaction removed a tombstone before a lagging writer saw it | Writer lag > `delete.retention.ms` | Keep `delete.retention.ms` ≥ 7 days; alert when lag approaches it; reconciliation repairs |
| Authority restored from backup, versions go backwards | Gate drops everything as "late" | Authority bumps its epoch; the new `(epoch, version)` compares as newer |
| Sequence gap (inventory 7 after 5) | Gate sees a non-contiguous sequence | Mark suspect; request a point read through `repair.v1` |
| Incompatible schema change | Schema registry compatibility check on publish | Rejected at the producer; consumers never see it |
| Engine cluster unavailable | Bulk errors, writer lag | Writers pause; serving continues on the stale index with a freshness flag; recall/policy uses the hydration blocklist |

### Lag runbook: "lag rises after throughput doubled"

The root answer [T05](../../questions/T05-consumer-lag.md) covers consumer lag in
general; this runbook applies it to the indexing pipeline.

1. **Localize:** is lag on all partitions or a few? A few suggests key skew or
   one slow instance. All suggests capacity or the sink.
2. **Split the time:** compare projector process latency with writer bulk
   latency and 429s. The sink is the usual bottleneck: merges, refresh, or
   too-small bulks.
3. **Check rebalances and GC:** frequent rebalances or long GC pauses stall all
   tasks.
4. **Fix in order:**
   - Batch and coalesce more.
   - Move backfills to the bulk lane.
   - Add writer instances, up to the partition count.
   - Raise the refresh interval during a backfill, but not for the fast lane.
   - Scale engine primaries.
   - Last, repartition through a migration.

## 14. Replication, consistency, availability and recovery

- **Consistency model:** per authority and key, monotonic and eventually
  consistent. A document combines the latest applied state of each authority,
  which is not a cross-authority snapshot. That's acceptable because search is
  advisory and checkout revalidates.
- **Durability:** RF 3, `min.insync.replicas=2`, `acks=all`, idempotent
  producers. Changelogs and standbys protect projector state.
- **RPO:** 0 for anything acknowledged by Kafka. The index and bitmaps are
  derived and can be rebuilt.
- **RTO:**
  - Projector task failover in seconds with standbys, about 1 minute without.
  - Writer restarts are immediate.
  - A full index rebuild runs side by side through
    [H05](H05-zero-downtime-migration.md); serving doesn't stop.
- **Rebuild epochs:** rebuilding projector state from authority snapshots plus
  replay restarts `projection_seq`. The new run uses `projection_epoch + 1`, so
  its encoded versions are higher than anything the old run wrote.
  - The default is to rebuild into a new index generation.
  - An in-place rebuild is allowed only after fencing the old projector and
    suppressing emission until the new state passes the old committed offsets.
    Otherwise a half-replayed state with a higher epoch could overwrite fresher
    documents.
- **Reconciliation:**
  - **Schedule:** daily for catalog and price, hourly for inventory.
  - **Method:** hash `(key, epoch, version)` into 4,096 buckets on both sides,
    compare the bucket digests, and diff only the mismatched buckets.
  - **Repair:** fixes go into `repair.v1` and flow through the gates.

## 15. Trade-offs, alternatives and future evolution

| Decision | Chosen | Alternative | Why |
|---|---|---|---|
| Stream processor | Kafka Streams (library, JVM, co-located with team services) | Flink | Flink offers richer event-time tools, savepoints and very large state; worth it if joins span many sources or state reaches TBs |
| Join mechanism | Processor API with explicit version gates | DSL KTable joins | DSL tables are last-write-by-offset; a late older event would overwrite. Newer versioned stores order by record timestamp, which helps only if that timestamp is the authority version |
| Event production | Outbox + CDC | Services dual-write DB and Kafka | Dual writes lose or reorder events on partial failure |
| Ordering guarantee | Per-authority versions | A global sequence | Independent authorities share no sequence; one would need a central bottleneck |
| Sink | Custom writer with versioned bulk | Off-the-shelf sink connector | Equivalent if the connector supports external versions, contiguous commits, DLQ and priority lanes |
| Stock in the document | Only the online in-stock flag; per-store stock in bitmaps | Store arrays in the document | 5,000/s reindexing of 5 KB docs versus about 1,000/s small deltas |
| Deletes | Soft-delete docs + projector tombstones | Hard deletes | Hard deletes forget versions after `gc_deletes`, which allows resurrection |

**Evolution:** per-field partial updates where the engine supports in-place
doc-values updates (Solr can update non-indexed, non-stored doc-values fields in
place), tiered storage for longer replay, automated repartitioning migrations,
and a freshness SLO per category.

## Cross-cutting concerns

- **Security and privacy:**
  - Inventory and price topics are internal and use ACLs per authority, so only
    the pricing service can produce `price.v1`.
  - A spoofed producer can't move versions, because each authority owns its
    topic.
  - No customer data flows here.
- **Idempotency and duplicates:** N1 at the gates, N5 at the sink, and a
  deterministic merge, so replaying any range is safe.
- **Observability:**
  - Freshness per authority, as watermark lag at p50 and p99
  - Lag per partition
  - Late, duplicate and gap counters by authority
  - Held and tombstoned counts
  - 409 rate, which is expected to be low; spikes indicate zombies or replays
  - DLQ depth
  - Reconciliation mismatch rate
- **Testing:**
  - Property tests: any permutation of the same event multiset yields the same
    final projection.
  - Duplicate and late injection.
  - Kill the writer between write and commit.
  - Zombie-writer simulation.
  - Tombstone-then-late-update.
  - Authority epoch bump.
  - Chaos: broker loss and engine 429 storms.
  - Soak at 20,000 events/s.
- **Deployment and rollback:**
  - Projector code changes that alter output start a new projection epoch in
    a new index generation.
  - Compatible changes roll out task by task.
  - Topic schemas evolve with backward compatibility.
- **Cost:** about 10 TB of Kafka retention and 68 GB of state per region.
  Coalescing and bitmaps keep engine write load near 2,700 docs/s instead of
  7,200.

## Interviewer follow-ups

1. **"Why not rely on Kafka ordering?"** Ordering holds only within a partition
   and only for one producer path. It doesn't hold across authorities, across
   replays, between priority lanes, across regions, or against a zombie writer.
   Versions make the outcome independent of arrival order.
2. **"Is this exactly-once?"** Within Kafka, yes: EOS v2 commits input offsets,
   state and outputs atomically. The engine isn't part of that transaction, so
   the sink is at-least-once with conditional versioned writes, which gives
   effectively-once state.
3. **"Inventory arrives before the product exists. What happens?"** It's applied
   to state and held invisibly. The catalog create makes the variant visible
   with current stock. Orphans expire after 7 days with a metric.
4. **"A price event has a newer event time but an older version."** The version
   wins, because clocks skew across producers. If the authority's versions are
   wrong, that's fixed at the authority with an epoch bump, not by guessing
   from timestamps.
5. **"Consumer lag doubled after traffic doubled. Walk me through it."** Use
   the runbook in section 13: localize to partitions, split projector time from
   sink time, check rebalances and GC, then fix in order.
6. **"Why can a deleted product come back?"** Through a late older update
   reaching the engine after its delete-version memory expired, or a lagging
   writer missing a compacted tombstone. The guards are projector tombstones,
   soft deletes, `delete.retention.ms` above the maximum lag, and reconciliation.
7. **"How do you rebuild without downtime?"** Use snapshot plus replay into a new
   index generation with a higher projection epoch, verify, and swap the alias.
   That's [H05](H05-zero-downtime-migration.md).
8. **"How do you know you didn't lose an event?"** Outbox plus CDC prevents loss
   at the source. Contiguous sequences detect gaps where available, and
   bucketed reconciliation catches the rest.

## Two-minute spoken close

"I treat each authority — catalog, price, inventory and policy — as an
independent stream with its own `(epoch, version)` per key, published through
an outbox and CDC. All four topics are co-partitioned by variant id. One Kafka
Streams task owns a variant across every stream.

Per-authority gates apply only strictly newer versions, so duplicates and late
events are no-ops, and I never compare versions across authorities. A variant
is visible only when its catalog record exists, isn't deleted and passes
policy. Inventory that arrives first is held, and a catalog tombstone dominates
every later event until a higher catalog version re-lists it.

EOS v2 makes offsets, state and outputs atomic inside Kafka. But the search
engine is outside the transaction. So the writer uses external versions,
commits offsets only over contiguous durable writes, and treats a 409 as
success. A crash after the write but before the commit just replays
idempotently, and a zombie writer gets rejected.

Per-store stock goes to bitmaps rather than documents. Fast and bulk lanes keep
backfills from hurting inventory freshness. And reconciliation repairs drift
through the same gates. Rebuilds use a higher epoch in a new index generation,
so they never overwrite fresher data."
