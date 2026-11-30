# T05. Consumer lag grows during a sale. Would you add consumers?

**Role-based synthesis, S01.**

## 1. Definition

Lag is the gap between source progress and consumer progress. Record count is useful but insufficient: user-facing freshness depends on age and downstream search visibility.

## 2. How it works

Inspect producer rate, records/time lag per partition, consumer throughput, sink latency/rejections, retries, rebalances, CPU/GC, thread pools, Kafka fetch/storage and oldest failed mutation. Correlate deployment/configuration changes before choosing mitigation.

Partition skew can hide behind healthy average lag. A hot entity may be limited by required per-key serialization. More consumers help only when partitions/tasks and sink capacity permit; otherwise they add contention/rebalance work.

## 3. Why it is needed

Blind scaling or retries can turn sink saturation into an outage. Separate restoration from diagnosis and identify the limiting stage.

## 4. Example

Index rejection rate rises with shard CPU after a refresh/mapping change. Roll back the offending change if safe, reduce write concurrency/batch pressure, isolate expensive enrichment and preserve durable events. Do not increase sink retries without bounded backoff/admission.

If arrival is 5,000/s and processing is 3,000/s, backlog grows 2,000/s. To drain a 600,000-record backlog in five minutes while arrival stays 5,000/s requires sustained processing of 7,000/s, assuming representative records and enough downstream capacity.

## 5. Trade-offs

Larger batches improve throughput but may increase latency/timeout/replay size. Coalescing replaceable full-state updates can help, but must not erase revocations or nonreplaceable deltas. A DLQ is a managed repair path, not a dumping ground.

## 6. Alternatives

Fix slow sink/query patterns, isolate workloads, repartition carefully, throttle upstream under policy, or add capacity at the actual bottleneck. Rebuild from snapshot only with a proven change boundary and current version/delete reconciliation.

## 7. Interview answer

“I would first locate whether lag is arrival-driven, partition-skewed or sink-bound. Adding consumers is useful only with spare task and downstream capacity. I mitigate overload, retain replayable work, and track source-to-visible age so a green offset metric does not hide stale products.”

**Follow-ups:** Scale partition count? Key remapping migration. One poison record? Observable quarantine, ownership and repair without falsely declaring complete freshness. How know restored? Lag age, sink success, sampled source/index versions and delete checks.
