# R01. Distributed logging system

> **PUBLIC CANDIDATE REPORT; Medium.** [R2-B original](https://leetcode.com/discuss/interview-experience/7183491/):
> anonymous Target Senior Engineer, explicit Round 2 HLD; team/location unknown.
> Published 13 September 2025; author says interviewed “today”, so interview/date
> asked **13 September 2025 inferred from that statement**, not independently
> verified. Historical S06 mirror says 12 September: unresolved one-day discrepancy,
> not independent corroboration. Rendered original inspected by coordinating
> researcher 7 December 2026. Historical duration/clock/timezone unknown.
> Report supports the prompt only; solution and numbers below are original assumptions.

**60-minute practice route:** 0-5 scope; 5-12 scale/model; 12-20 API/storage;
20-35 ingestion/query; 35-48 overload/failures; 48-55 recovery/security;
55-60 follow-ups/closing.

## 1. Clarifying questions

Application logs or a financial audit ledger? Is loss permissible before
acknowledgment? What volume, retention, tenant isolation, query patterns, alerting
and data-residency rules apply? Are logs sensitive? Must full-text search be
immediate? What happens when an agent's disk fills?

Assume multi-tenant operational logs, at-least-once ingestion with possible
duplicates, durable acceptance before acknowledgment, 7 days searchable and 30
days archived. Logs are not the only evidence for regulated financial records.
Live tail and saved searches are extensions, not an unbounded analytics engine.

## 2. Functional requirements

Agents batch/compress logs, spool during outages and attach stable event IDs.
Gateways authenticate tenant identity, validate/redact, enforce quotas and append.
Index asynchronously; retain immutable archives; query by tenant/time/service/
trace and bounded full text. Return visibility lag and explicit partial coverage.
Support deletion/retention policy, export, repair and operational alerts.

## 3. Nonfunctional requirements and SLOs

Assume 100k events/s average, 3x peak; durable-acceptance p99 <500 ms within quotas;
99% accepted logs searchable within 30 seconds; typical bounded query p99 <2 s.
99.9% ingestion availability does not guarantee no loss from an unspooled agent.
Define acknowledgment durability, agent loss policy and archive RPO separately.

No cross-tenant result/cache leak. Resource consumption per query/tenant is
bounded. During overload reject explicitly with retry guidance rather than
acknowledge data that is merely in process memory.

## 4. Capacity estimates with explicit calculations

| Assumption/calculation | Result |
|---|---|
| 100k/s x 500 bytes | 50 MB/s raw ingress |
| 50 MB/s x 86,400 | 4.32 TB/day raw |
| Assumed 4:1 compression | 1.08 TB/day compressed payload |
| 30 days x 1.08 TB | 32.4 TB archived payload before redundancy |
| 7 days x 4.32 TB x assumed 1.5 index expansion | 45.36 TB primary searchable index |
| Primary + one replica | 90.72 TB before disk headroom |
| 300k/s peak x 500 bytes x 600 s backlog | 90 GB raw ten-minute peak buffer |

Compression differs by content and field indexes; do not apply 4:1 blindly to
search storage. For one service producing 2k/s, ten minutes x 500 bytes needs
600 MB raw local spool, plus metadata and headroom. Partition/shard counts follow
benchmarked writes, query fan-out, skew and recovery, not average GB alone.

## 5. Entities, invariants, state machines, and data model

`LogEvent(tenant, producer_id, boot_id, sequence, event_time, ingest_time,
service, severity, trace_id, message, schema_version)`; event identity includes
producer boot ID to avoid restart sequence collisions. `Batch(id, checksum,
event_ids)`; `ArchiveManifest(object_keys, source_offset_ranges, checksums)`;
`QueryCursor(tenant, filters_hash, snapshot, sort_keys, expiry)`.

Batch states: `SPOOLED -> SENT -> DURABLY_ACCEPTED -> LOCAL_GC`; indexing and archive
are independent downstream states. Ack means replicated-log durability under the
chosen broker policy, not query visibility or archive completion.
Per-tenant/event-ID uniqueness suppresses duplicates within the documented
dedupe horizon. Longer retries can still appear twice unless a durable ledger
or deterministic index identity covers them.

**Worked example:** agent sends batch b17; gateway persists it but acknowledgment
is lost. Retry carries identical IDs. Indexer uses deterministic document IDs,
so one visible document results; archive may contain duplicate physical events,
whose query/export semantics explicitly deduplicate or disclose duplicates.
Do not promise “exactly once” from network retries alone.

## 6. API design and contracts

`POST /v1/log-batches` with tenant resolved from service identity, stable batch ID,
checksum, bounded events and encoding. Return 202 only after durable append,
with batch ID and accepted count. Invalid schema 422; unauthorized 403; capacity
429/503 and Retry-After. Specify whole-batch rejection versus item errors;
choose atomic validation before append for this design.

`POST /v1/log-search` accepts bounded time range, filters, query and limit.
Return events plus `coverage`, `visible_through` and cursor; `partial=true` only
if caller opted into partial results. A missing required shard returns failure,
not empty success. Event-time and ingest-time search are distinct options.
Export returns an asynchronous job with permission-checked download.

## 7. Database choices, schemas, constraints, and indexes

Kafka supplies durable buffering with explicit replication/acks/min-insync
policy. Object storage holds immutable compressed columnar blocks and verified
manifests. OpenSearch/Elasticsearch or a log-oriented columnar engine serves
bounded queries; compare full-text capability, field cardinality, cost and team
operations. PostgreSQL holds tenant quotas, saved queries and export metadata,
not the entire event firehose.

Index partitioning uses tenant buckets plus time windows, not one tiny shard per
tenant/day. Exact fields service/severity/trace ID are keyword; message analyzed
only where needed; arbitrary labels have cardinality limits. Archive object
keys include tenant/time/bucket and immutable UUID. Never expose raw object paths
as an authorization model.

## 8. High-level architecture diagram

![Distributed logging architecture](../diagrams/logging-architecture.svg)

Archive and index workers are separate consumer groups; a slow query index must
not prevent durable archival. The diagram's archive-to-index dependency is a
rebuild path, not mandatory synchronous indexing.

## 9. Explanation of every component

Agent buffers bounded batches and reports drops/spool age. Ingestion gateway
does auth, quotas, schema/redaction and durable acceptance. Kafka decouples
bursty producers from consumers. Archive workers write checksummed objects and
manifests before acknowledging their own progress. Index workers inspect
per-item outcomes and acknowledge only durable completed prefixes. Query gateway
enforces tenant/time/complexity limits and merges deterministic sorted results.
Control plane manages retention, schemas and tenant quotas. Reconciler verifies
manifest/offset coverage and index visibility; alerts use dedicated budgets so
expensive ad-hoc queries cannot starve them.

Java/Kotlin agents avoid unbounded async queues; bounded spool and explicit
flush/shutdown deadlines are more important than simply adding threads.

## 10. Critical request sequence diagram

![Logging acceptance and query sequence](../diagrams/logging-sequence.svg)

Agent persists local batch -> gateway validates -> replicated append -> durable
ack -> agent can discard local data. Consumers independently archive/index.
On restart, replay deterministic identities and inspect bulk-item failures.

Queries authenticate -> select tenant/time shards -> apply filters near data ->
merge bounded top results using `(event_time, event_id)` -> return cursor and
coverage. Late events can appear behind a keyset cursor; use PIT snapshots for
stable pagination or explicitly choose live semantics. Time skew cannot be fixed
by pretending event timestamps are ingest order.

## 11. Scaling, partitioning, hot keys, and regional strategy

Partition ingest by tenant plus producer/bucket; one large tenant must not own
one hot partition. Preserve only promised producer-local order, not global order.
Route trace queries by time/tenant and optional trace index. Limit wide scans;
archives use async analytical scans rather than hammering hot search nodes.

Regional ingestion respects residency; accepted regions replicate/archive under
explicit RPO. Failover with stable IDs tolerates retry. Do not copy restricted
tenant data cross-region without policy. Separate hot ingest, query and archive
capacity and benchmark largest-tenant skew.

## 12. Caching, queues, retries, backpressure, and DLQs

Cache only tenant-authorized bounded query/snapshot results; keys include scope,
query/filter, time range and snapshot. Short TTL for live-tail metadata.
Cache miss is rate limited; Redis outage does not erase durable events.

Agent retries transient failures with bounded jitter and spool limits; gateway
returns capacity signals. Declare drop priority if business permits dropping
debug logs, expose drop counters and never apply that policy to mandatory audit
events. Quarantine malformed/oversized records with redacted samples and owners.
Queue retention must exceed realistic repair/restore times. Downstream saturation
pauses/throttles work without unsafe offset advancement.

## 13. Bottlenecks and failure scenarios

Broker full: reject unaccepted batches and preserve spool; scale/remediate, do not
silently drop acknowledged data. Index down: retain/archive, expose search lag.
Archive worker crashes after object write: immutable IDs/manifests make repeat
publication safe. Hot tenant: quota/bulkhead. Mapping explosion: strict schemas.
Clock skew: retain event and ingest times and warn, not reorder by unreliable
clocks. Sensitive payload: redaction before broad indexing plus targeted purge.

Metrics: accepted bytes, rejection/drop rate, oldest spool, lag by consumer,
archive coverage gaps, per-tenant query cost/p99, shard rejection and purge age.
Tests: batch contracts, replay identities, lost-ack retries, archive manifests,
tenant isolation, skewed load/soak, broker exhaustion, index outage and restore.
Use synthetic logs with no real secrets.

## 14. Replication, consistency, availability, and recovery

Acceptance is strong only relative to chosen broker durability; search/archive
visibility is eventual. Broker replicas are not long-term backups. Archive
checksums/manifests and periodic restore tests establish recovery.

Restore query indexes from archive plus retained tail, deduplicate identities,
verify tenant/time coverage and only then declare fresh. Define separate accepted
data RPO and search RTO; assume a four-hour hot-index restore target requiring
measurement. Fence writers to manifests/control metadata. A quorum claim alone
does not prove a global log order or exactly-once downstream effects.

## 15. Trade-offs, alternatives, and future evolution

Full-text indexes cost more than compressed archive/columnar scans. Short hot
retention plus archive reduces cost at slower historical query latency. Early
redaction protects privacy but can remove debugging value; agree schema and
access policy with security/operations. Encryption, tenant-scoped credentials,
bounded exports, audit access and deletion/legal-hold policy are mandatory.

Rollout agents gradually, dual-read sampled indexes, compare counts/coverage and
canary retention changes. Rollback must not delete newly accepted schemas; retain
compatible readers. Main costs: indexed fields, replication, retained bytes and
wide scans. Add anomaly detection only after reliable collection/visibility.

**Follow-ups:** Global total order? Not needed; expensive and harms throughput.
What if disk fills? Explicit backpressure/drop policy by class, never false ack.
Can logs be perfectly deduplicated forever? Only with durable identity retention
and costs; state the horizon. Why separate archive/index groups? Independent
failure/rebuild timelines and hot-storage costs.

**Closing:** “I distinguish durable acceptance from search visibility. Bounded
agents send stable event identities into replicated buffering; independent
consumers archive and index with replay-safe outcomes. Queries are tenant/time
bounded and disclose coverage. The hard parts are overload, retention, sensitive
data and recovery proof, so I would operate on lag age and coverage rather than
just successful HTTP responses.”
