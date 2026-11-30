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

Compute query frequency in five-minute windows. Key by normalized query and market. Choose event time, an explicit late-data allowance and whether consumers see interim updates or final results. Persist output as absolute versioned aggregate snapshots if an external sink might replay; do not repeatedly increment on replay.

## 5. Trade-offs

Repartitioning increases network/disk work. Hot keys concentrate state/CPU. Restoring large stores takes time; standby replicas improve recovery at storage cost. Global tables replicate more data per instance; they are not free scaling.

## 6. Alternatives

Plain consumers are simpler for independent writes. Flink may fit complex event-time workflows; SQL batch jobs fit relaxed latency. Choose based on operational needs, not framework popularity.

## 7. Interview answer

“I distinguish event streams from keyed table state, then choose keys, time semantics and late-data policy before the topology. Stateful operators need partitioning, changelog recovery and bounded retention. I would validate exact operator behavior against the deployed version and keep external sink writes replay-safe.”

**Follow-ups:** Why didn't all prior enrichments change? Stream-table semantics. Lost pod? Restore task state/changelog and fence ownership. Late event after window closes? Apply declared drop/correction policy and metrics, not silent arbitrary reopening.
