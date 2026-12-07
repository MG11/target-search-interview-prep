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

### Design walkthrough

![Durable source capture, replay-safe indexing and offset recovery](../diagrams/kafka-correctness-detailed.png)

[Editable diagram](../diagrams/kafka-correctness-detailed.svg).

**Mental model: a delivery receipt can be lost even when the parcel arrived.** A consumer must tolerate "I don't know whether the previous attempt finished" without corrupting the destination.

The first lane covers source capture. Catalog mutation and outbox intent commit together. The relay can publish the same intent more than once. Kafka stores the event under the entity key so events normally retain that key's partition ordering. This avoids a source database commit followed by a lost best-effort publish.

The second lane applies external effects. Read a record, validate its schema, atomically apply its full replacement state under a source-version guard, obtain a durable sink acknowledgment, then mark its offset complete. Commit only the contiguous completed prefix of the partition. The sink is outside Kafka's transaction boundary.

The third lane handles failure/replay. If the process dies after the sink write but before the offset commit, another consumer reads the event again. It uses the same entity/version, so the sink recognizes a duplicate/stale mutation. Deletion markers preserve this protection even if an old snapshot is replayed much later.

**Concrete offset example:** offsets 11, 12 and 13 are processing concurrently. Offset 12 finishes first; 11 is unresolved. Committing 13 as the next offset would skip 11 after restart. Wait for 11, then advance only through the fully completed prefix. Kafka commits the next offset to read, not "the number of a successful record".

Suppose product v7 is applied, then v9 deletes it. Replaying v7 must leave the v9 tombstone intact. A newer full-state event v10 may legitimately recreate it only if the source contract permits that transition. Event-ID deduplication alone cannot decide whether distinct v7 and v9 events are newer.

For a same-version/different-payload conflict, verify content/provenance if the contract requires it and surface a source violation; do not arbitrarily overwrite. Sink-native version rejection is an observed outcome, not a generic exception to silently swallow.

**Failure distinctions:** sink timeout may mean the write succeeded, so retry with the same guarded identity. Invalid schema requires observable quarantine/repair, and freshness remains unresolved for affected entities. Noncommutative "add one" events need event deduplication/sequence rules rather than the latest-replacement-state protocol used here.

**Operational boundary:** Kafka retention must cover expected consumer downtime and repair/rebuild needs. If the event is no longer retained, a consumer restart is not sufficient; use a validated source snapshot/change boundary. Never advertise complete freshness merely because retained offsets were exhausted.

**Check the design:** crash before write reprocesses normally; crash after write is harmless; an incomplete earlier offset is not skipped; rebalance ownership is safe; old updates cannot undo deletes; external writes are not claimed to be covered by Kafka exactly-once transactions.

Apply version 7, crash, replay 7: no change. Delete at 9, replay update 8: remains deleted. Retain versioned tombstones or a minimal durable version ledger for the permitted replay/backfill horizon; short-lived engine delete metadata is insufficient for arbitrary old replay.

For replacement state, a newer full event can supersede an older event. For noncommutative deltas, skipping/reordering is unsafe without a different sequence/deduplication protocol. Define the event semantics first.

## 5. Trade-offs

Versions require a source ordering contract, retention and repair. Duplicate event IDs detect repeated events but do not by themselves identify which of two different updates is newer. Poison data must be surfaced/quarantined with ownership, not silently skipped while claiming full freshness.

## 6. Alternatives

Transactional outbox/CDC ensures committed source changes are captured. Same-database effects and progress can share a transaction. Kafka-native workflows can use supported Kafka transactions; external workflows still require sink-specific handling.

## 7. Interview answer

“The record can replay, so I acknowledge only after a durable sink operation and make the sink accept only newer authoritative versions. I retain deletion protection across replay and commit only completed partition prefixes. Exactly once is a boundary-specific guarantee, not a property I assign to the entire system.”

**Follow-ups:** Same version/different payload? Source contract violation; alert/quarantine rather than arbitrary replacement. Event time as version? Clocks/late delivery make it unsafe without source guarantees. Backfill? Same version guard and proven snapshot/change boundary.
