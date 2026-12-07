# P02. Incremental catalog indexing and minimal-downtime rebuilds

> **PUBLIC CANDIDATE REPORT + ENGINEERING SYNTHESIS; Medium for the reported
> ingestion theme, Practice only for the Search-specific constraints.**
> [R2-F](https://leetcode.com/discuss/post/5726972/target-sr-engineer-bangalore-by-anonymou-qcts/):
> Senior, Bengaluru, explicit one-hour R2 HLD, ingestion pipeline for data-driven
> development; published 2 September 2024, interview/date asked unknown.
> [R2-C](https://leetcode.com/discuss/post/5176997/target-l5-offer-bengaluru-by-anonymous_u-4jxx/):
> Senior Bengaluru, ingestion in R4 (not R2), published 19 May 2024, interview
> unknown. Original rendered reports inspected by coordinator 7 December 2026.
> Search-index specialization is original role practice using [historical S01/S05](../../sources.md),
> inspected 30 November 2026. No report supplies the scale or source-version
> contract below; all are assumptions. No claim about Target internals.

**60-minute route:** 0-5 scope/invariants; 5-12 estimates; 12-20 contracts/state;
20-35 topology and replay; 35-48 rebuild/failures; 48-55 recovery/ownership;
55-60 follow-ups/closing.

## 1. Clarifying questions

Are events full-state replacements or noncommutative deltas? Who assigns version?
Can products be deleted/recreated? Are price/catalog/inventory independently
versioned authorities? What does source snapshot/CDC guarantee? How long may
replay/backfill run? Is missing a restriction update worse than temporary absence?

Assume one canonical product authority emits full searchable product state with
monotonic `(source_epoch, revision)` per stable ID and explicit deletes. Independent
authorities are not collapsed into a fake shared timestamp: join their separately
versioned projections or negotiate an owning canonical service.

## 2. Functional requirements

Capture every committed mutation, normalize/validate it, enrich asynchronously,
update a derived search index, and measure commit-to-visible freshness. Handle
duplicates/reordering, poison data, restarts and rebalances. Build a compatible
new generation while serving the old, verify and atomically switch, retain a
current rollback generation and repair drift.

Full replacement permits a newer state to supersede older states. An inventory
decrement or financial event cannot use this shortcut; it needs sequenced,
deduplicated delta processing with different invariants.

## 3. Nonfunctional requirements and SLOs

Assume 99% ordinary changes visible within 60 seconds, accepted source mutations
never silently lost, no stale overwrite or delete resurrection, and 99.9% serving
availability during rebuild. Pipeline backlog health is independent of query
availability. Hard safety removals require a separate immediate deny boundary.

Assume derived-state recovery target 4 hours and planned cutover interruption
below one second; these are goals to validate, not guaranteed engine features.
Resource usage remains bounded under poison records and sink overload.

## 4. Capacity estimates with explicit calculations

| Assumption/calculation | Result |
|---|---|
| 10M documents x 5 KB source | 50 GB snapshot payload |
| 1k events/s average x 2 KB | 2 MB/s or 172.8 GB/day |
| 3 days x 3 replicas x 172.8 GB | 1.5552 TB raw log payload |
| Burst arrival 5k/s, sink 3k/s | Backlog increases 2k/s |
| 600k backlog / 300 s + 5k arrival | 7k/s required to drain in 5 minutes |
| 10M / 10k snapshot records/s | 1,000 s ideal scan/apply time |

The 1,000 seconds excludes snapshot creation, enrichment, throttling, merge,
live catch-up, verification and replica recovery. If live plus snapshot work
exceeds sink throughput, catch-up never converges. Reserve production serving
headroom and throttle snapshot work first. Size partitions by skew/parallelism,
not solely byte rate; a 24-partition trial is not a derived production answer.

## 5. Entities, invariants, state machines, and data model

`Mutation(event_id, entity_id, epoch, revision, operation, schema, payload_hash,
committed_at, source_position)` carries full state/tombstone.
`AppliedState(entity_id, epoch, revision, payload_hash, deleted)` lives at the
atomic sink boundary. `Generation(id, schema, state, snapshot_token,
captured_offsets, verified_offsets)` tracks rebuild.

Compare source-defined epoch/revision lexicographically only if authority
guarantees epoch ownership and monotonicity. Do not generate epochs independently
in consumers. Equal version/equal payload is duplicate; equal version/different
payload is a conflict surfaced to an owner. Lower version is observed stale.

Generation: `BUILDING -> CATCHING_UP -> VERIFIED -> ACTIVE -> RETIRED`, or FAILED.
Per-entity state may become tombstoned and later recreated only by newer authority.
Tombstone GC requires proof no permitted source/replay can carry older state.

**Worked race:** snapshot v5 is delayed; delete v7 applies; update v6 arrives;
both older writes are rejected. Sink ack v7 then crash before offset commit:
replay v7 is harmless. Offsets 11 and 12 processed concurrently: finishing 12
does not authorize committing 13 until 11 is durably resolved.

## 6. API design and contracts

Internal events use a versioned schema and bounded size. Supported operations
`UPSERT`/`DELETE`; missing title is invalid for UPSERT, not an implicit delete.
Transport arrival timestamp is not source order.

```json
{"event_id":"e7","entity_id":"p1","source_epoch":2,"revision":7,
 "operation":"DELETE","schema_version":1,"payload":null}
```

`POST /admin/generations` accepts schema/model/snapshot plan plus idempotency key;
returns 202 and generation ID. `GET /admin/generations/{id}` returns real state,
coverage/lag and validation errors. `POST /admin/activate` requires expected
active-generation revision and VERIFIED candidate; conflict 409, unauthorized
403, not-ready 422. Activation must CAS the authoritative registry.

Quarantine/replay APIs are authenticated, audited and bounded by entity/version/
source position. Operator acknowledgment of quarantine is not equivalent to a
successful index mutation or full freshness.

## 7. Database choices, schemas, constraints, and indexes

Authority DB mutation and outbox insert share one ACID transaction; unique
`(entity_id, epoch, revision)` assumes one canonical event. CDC is an alternative
when its snapshot/change boundary and operational support are established.

Kafka key is entity ID, replication/acks/min-insync settings match durability
policy. Normalized topic is a canonical changelog. Kafka Streams KTable/state
stores support keyed projection; changelogs/standbys recover local state.
`processing.guarantee=exactly_once_v2` is considered only with compatible deployed
versions and Kafka boundaries, not as an external-index transaction.

External index uses atomic version-conditional writes and durable tombstones/
version ledger. If epoch/revision cannot fit native version semantics, use a
transactional conditional state owner or a proven serialized/fenced writer
protocol; do not silently truncate or hash the version.

## 8. High-level architecture diagram

![Version-aware ingestion and rebuild architecture](../diagrams/streaming-architecture.svg)

Live and snapshot inputs share the same version gate. An independent registry
controls activation; telemetry does not authorize cutover automatically.

## 9. Explanation of every component

Authority/outbox captures committed state; relay may publish duplicates. Kafka
buffers and retains replay. Schema validator enforces compatibility and surfaces
poison records. Kafka Streams normalizer uses typed keys/value schemas, explicit
repartitioning and state semantics. Optional enrichment is isolated from lexical
freshness. Sink writer records real per-item outcomes; bulk HTTP 200 does not
mean every item succeeded. Snapshot worker supplies proven-boundary full states.
Reconciler checks source/index versions and missing deletes. Registry/control
plane owns generation lifecycle and CAS activation.

JVM specifics: task count is bounded by partitions/topology, state restore may
dominate restart, blocking external I/O must not stall stream threads indefinitely.
Bound batches, pools and in-flight per partition. A stream-table join does not
re-enrich every old record when its table changes; choose table-table semantics
or explicit reprocessing if that behavior is required.

## 10. Critical request sequence diagram

![Replay-safe mutation sequence](../diagrams/streaming-sequence.svg)

Commit source plus outbox -> publish -> validate -> conditional sink apply ->
check durable per-item outcome -> advance contiguous completed offset prefix.
On retry, version comparison resolves duplicate/stale safely; conflict is explicit.

Rebuild: obtain consistent snapshot and capture boundary; start/retain changes;
scan snapshot to candidate generation; apply live changes through same gate;
catch up to documented per-partition barrier; reconcile versions/deletes and
quality/load; CAS activation. There is no single global Kafka offset. Do not
equate “consumers running” with complete coverage.

Keep old generation live-updated during rollback. New cursors bind candidate
generation; old cursors remain compatible until expiry. Stop only after rollback,
cursor and replay obligations are discharged.

## 11. Scaling, partitioning, hot keys, and regional strategy

Parallelize across entity partitions, preserve sink safety under rebalances.
More consumers than tasks add no throughput. Key remapping needs controlled
partition migration. Isolate large/hot entities and expensive enrichment.
Coalesce full state only when revocation/delta semantics permit it.

One fenced source write owner per entity; regional derived indexes follow source
order. A partitioned region may serve safe stale public content but cannot
invent a new source epoch. Region promotion uses authoritative ownership fencing.
Restore throughput and retention need enough slack for a region-sized rebuild.

## 12. Caching, queues, retries, backpressure, and DLQs

Enrichment cache uses canonical content fingerprint plus model/version, not just
product ID. Negative cache has bounded life and explicit failure semantics.
Response caches include generation and policy scope; warming is rate limited.
Cache loss cannot alter durability.

Sink rejection triggers bounded exponential backoff/jitter and pause/admission
control while respecting Kafka poll/ownership requirements. Do not keep
unbounded memory while paused. Use framework-supported pause/async sink ownership
or explicit architecture, not arbitrary sleeping in stream threads.

Quarantine stores redacted error metadata, source position and repair owner;
alert on oldest age and affected correctness class. Replaying a repaired record
still uses source versions. A new-topic DLQ is not automatic resolution.
If source storage fills, protect durable acknowledged data, throttle producers,
expand/recover capacity and communicate freshness impact; never casually shorten
retention below recovery obligations.

## 13. Bottlenecks and failure scenarios

Crash after sink write: replay no-op. Commit-before-write: data loss, prohibited.
Poison latest update: tracked stale entity, not green freshness. Rebalance with
old in-flight task: generation/source version guards plus ownership fencing where
required. Compacted delete marker expires before old replay: resurrection risk;
retain explicit version protection. Bad schema: halt activation, repair producer/
compatibility rather than discard mandatory data.

Measure source-to-visible age, per-partition lag/skew, bulk-item rejection,
quarantine age, version conflicts, refresh/merge pressure, restore duration,
rebalances, heap/GC/native memory and oldest unapplied safety mutation.
P0: stabilize sink by throttling snapshot/optional work, rollback offending
change, communicate stale cohorts and assign repair/verification owners.

Tests: replay permutations including delete/recreation, concurrent same-version
conflict, partial bulk failure, contiguous offset tracker, snapshot/live races,
rebalance injection, schema contracts, skewed load/soak, source-log exhaustion
simulation and restore drills. The local Python model demonstrates only
single-process atomic latest state, not Kafka or external durability.

## 14. Replication, consistency, availability, and recovery

Exactly once is scoped. Kafka transactions can coordinate Kafka records, offsets
and supported state; the external sink remains at-least-once plus idempotency/
versioning. Rebuildability requires intact source snapshot and logs, not faith.
Replicas can replicate bad state and are not an independent backup.

Define separate source acknowledgment RPO, event retention, derived-index RTO
and quarantine recovery policy. Restore generation metadata, source-compatible
snapshot and replay positions; fence competing owners; reconcile all versions/
deletes; then enable traffic gradually. Anti-entropy repairs latent gaps.

## 15. Trade-offs, alternatives, and future evolution

Outbox adds relay/retention operations but closes the DB/publish gap. CDC reduces
application code yet depends on log/schema operations. Streams is useful for
stateful keyed processing; a plain consumer is simpler for independent writes;
Flink may suit complex event-time workloads. Compaction is not unlimited history.

Roll out backward-compatible event schemas, shadow projections, canary cohorts
and explicit rollback gates. Budget double generation storage, replication,
restore network and enrichment cost. Least-privilege topics/index credentials,
encrypted payloads, redacted quarantine and audited replay protect privacy.
Teams agree source/version ownership, freshness definitions, on-call and rollback
approvers before launch.

**Answered follow-ups:** Can adding consumers fix lag? Only with available tasks
and downstream capacity; 7k/s is needed in the worked drain case. Can an older
snapshot overwrite live state? Not through the shared atomic version gate.
When can tombstones disappear? Only after every replay/backfill source is fenced
past their versions or equivalent durable version protection remains.

**Two-minute close:** “I make the index a replay-safe full-state projection with
source-defined versions, retained deletes and durable per-item acknowledgments.
Kafka buffers work, but external writes still need their own correctness
boundary. Rebuilds share the same gate, use a proven snapshot/change boundary,
and activate only after catch-up and reconciliation. I retain a live rollback
generation and measure source-to-visible age rather than confusing offsets with
user freshness. Operationally I protect the sink, bound work, and make poison
data somebody's visible repair obligation.”
