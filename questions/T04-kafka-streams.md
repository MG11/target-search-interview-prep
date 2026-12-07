# T04. Explain Kafka Streams, joins, windows and late events

**Role-based synthesis, S01.** Do not present study as production ownership.

## 1. Definition

Kafka Streams is a JVM library for processing Kafka records with stateless operations and partitioned stateful operators. A KStream represents events; a KTable represents keyed changelog state.

## 2. How it works

`map/filter` can be stateless; key changes/grouping may require repartitioning. Stateful aggregation and joins rely on correct co-partitioning, local state stores and changelogs for recovery. Tasks map to input partitions; adding instances beyond runnable tasks does not create more parallelism.

A stream-table join typically enriches arriving stream events with table state available to that processing operation; a table update does not automatically re-enrich every historical event. Table-table joins maintain changed joined state. If a product changes after an order event, decide whether historical or current product attributes are required.

Tumbling windows are disjoint intervals; hopping windows overlap; session windows group activity separated by inactivity. Event-time timestamps drive stream-time progress; wall-clock processing time is different. Grace allows some late data; beyond-grace behavior and correction policies must be explicit. Out-of-order data is not automatically “wrong.”

Exact join/window/time semantics depend on the chosen Kafka Streams version and operator, including versioned-store capabilities. State retention must support the configured window/grace and replay contract. Final-window suppression adds buffering/latency and needs bounded memory.

## 3. Why it is needed

Continuously compute keyed aggregates, joins and derived state without treating every event as an independent database transaction. Recovery uses persisted/logged state rather than trusting an in-memory map.

## 4. Example

### Design walkthrough

![Stream partitioning, windowed state and changelog recovery](../diagrams/kafka-streams-detailed.png)

[Editable diagram](../diagrams/kafka-streams-detailed.svg).

**Mental model: a stream is a diary; a table is the latest record for each key.** A diary keeps individual changes. A table answers "what is the current known value for this key?" A stateful processor continuously turns diary entries into a useful table.

The first lane prepares events. Receive query events with event ID, query, market and event timestamp. Validate and normalize; select `(market, normalized_query)` as the aggregation key. If the upstream partition key differs, repartition so one task owns the relevant keyed state. This is real network/storage work, not just renaming a field.

The second lane computes a five-minute count. For the window `[10:00, 10:05)`, add qualifying events to that key/window state. Store updates locally with a durable changelog and produce aggregate updates. Downstream users may receive interim counts or an explicitly final result; these are different contracts.

For an illustrative two-minute grace, an event timestamped 10:04 may still update its window if the operator's stream-time has not advanced beyond the configured close boundary. An event arriving at wall-clock 10:06 is not automatically late or accepted: the selected timestamp extractor, operator and stream-time progress decide. Verify precise boundaries against the deployed version.

The third lane restores/reconciles state. A replacement task restores its local store from its supported changelog/checkpoint, acquires correct ownership and resumes input. Kafka-native transactional processing can keep supported state/output/progress consistent. If exporting to an external search/database sink, publish absolute aggregate snapshots with an ownership-safe monotonic version and conditional apply.

An absolute snapshot such as `count=250` can replay harmlessly under that protocol. Replaying "add 250" doubles the count. Versions must come from a contract that survives task ownership changes; a counter that resets to 1 on pod restart is not enough.

**Join example:** an order event joins the current known product table to get category. If that product changes category later, a stream-table join does not automatically rewrite every historical order enrichment. For historical reporting, use the appropriate event-time/versioned lookup semantics; for current-state enrichment, model explicit re-enrichment. State the business question before choosing an operator.

**Sizing intuition:** 100,000 active query keys across two retained windows produce 200,000 logical count entries before store overhead, changelog copies and grace effects. Hopping windows multiply memberships; final suppression adds buffers. Bound cardinality and retention, then measure restoration time.

**Check the design:** events with the same aggregation key reach the correct task; beyond-grace data follows a measured correction/drop policy; pod restart reconstructs state; hot keys do not disappear inside average lag; external projection replay cannot double-increment.

Compute query frequency in five-minute windows. Key by normalized query and market. Choose event time, an explicit late-data allowance and whether consumers see interim updates or final results. Persist output as absolute versioned aggregate snapshots if an external sink might replay; do not repeatedly increment on replay.

## 5. Trade-offs

Repartitioning increases network/disk work. Hot keys concentrate state/CPU. Restoring large stores takes time; standby replicas improve recovery at storage cost. Global tables replicate more data per instance; they are not free scaling.

## 6. Alternatives

Plain consumers are simpler for independent writes. Flink may fit complex event-time workflows; SQL batch jobs fit relaxed latency. Choose based on operational needs, not framework popularity.

## 7. Interview answer

“I distinguish event streams from keyed table state, then choose keys, time semantics and late-data policy before the topology. Stateful operators need partitioning, changelog recovery and bounded retention. I would validate exact operator behavior against the deployed version and keep external sink writes replay-safe.”

**Follow-ups:** Why didn't all prior enrichments change? Stream-table semantics. Lost pod? Restore task state/changelog and fence ownership. Late event after window closes? Apply declared drop/correction policy and metrics, not silent arbitrary reopening.
