# T03. What happens if a consumer crashes after indexing but before committing?

**Role-based synthesis, S01.** Must-prepare correctness question.

## 1. Definition

At-least-once delivery permits replay. A consumed offset identifies progress; an idempotent/version-checked sink prevents replay from corrupting externally stored state. Kafka's transaction guarantees have a defined boundary.

## 2. How it works

Process the event, durably apply a conditional sink mutation, then commit the next offset. A crash between sink acknowledgment and offset commit replays the record. Stable entity IDs and authority-defined monotonic versions make that replay an observed no-op.

Do not commit before the durable sink result. In concurrent processing, commit only a contiguous completed prefix per partition: finishing offset 12 does not prove offset 11 succeeded. Own partition assignment correctly during rebalances; stale workers need fencing or sink-safe versions.

Kafka orders records within a partition, not across all partitions. Key by stable entity when entity ordering matters. Increasing partition count may remap keys; migrate deliberately rather than assume old order survives.

Kafka Streams exactly-once processing can coordinate consumed offsets, Kafka outputs and supported transactional state. It does not atomically include arbitrary Elasticsearch/REST effects. An external sink needs its own replay/ordering contract.

## 3. Why it is needed

Offsets alone cannot prevent duplicate effects or stale overwrites. A client-side read-then-blind-write version check also races; use native atomic external-version/CAS semantics or transactional equivalent.

## 4. Example

Apply version 7, crash, replay 7: no change. Delete at 9, replay update 8: remains deleted. Retain versioned tombstones or a minimal durable version ledger for the permitted replay/backfill horizon; short-lived engine delete metadata is insufficient for arbitrary old replay.

For replacement state, a newer full event can supersede an older event. For noncommutative deltas, skipping/reordering is unsafe without a different sequence/deduplication protocol. Define the event semantics first.

## 5. Trade-offs

Versions require a source ordering contract, retention and repair. Duplicate event IDs detect repeated events but do not by themselves identify which of two different updates is newer. Poison data must be surfaced/quarantined with ownership, not silently skipped while claiming full freshness.

## 6. Alternatives

Transactional outbox/CDC ensures committed source changes are captured. Same-database effects and progress can share a transaction. Kafka-native workflows can use supported Kafka transactions; external workflows still require sink-specific handling.

## 7. Interview answer

“The record can replay, so I acknowledge only after a durable sink operation and make the sink accept only newer authoritative versions. I retain deletion protection across replay and commit only completed partition prefixes. Exactly once is a boundary-specific guarantee, not a property I assign to the entire system.”

**Follow-ups:** Same version/different payload? Source contract violation; alert/quarantine rather than arbitrary replacement. Event time as version? Clocks/late delivery make it unsafe without source guarantees. Backfill? Same version guard and proven snapshot/change boundary.
