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

### Design walkthrough

![Locate ingestion bottlenecks, control pressure and verify recovery](../diagrams/consumer-lag-detailed.png)

[Editable diagram](../diagrams/consumer-lag-detailed.svg).

**Mental model: a queue at a checkout counter.** More people arrive than the counter can serve, so the line grows. Adding people to the back room will not help if the checkout terminal is the actual bottleneck.

The first lane is the ingestion path: producers append changes, Kafka partitions buffer them, consumers transform them, and the index accepts/refreshes them. Measure arrival rate and successful throughput at each stage. Count lag and age per partition; also measure source-commit-to-visible time, because a completed consumer write does not necessarily mean a searchable product.

The second lane diagnoses the limiting resource. Is one partition hot, all consumers CPU-bound, embedding inference slow, or the sink rejecting work? Inspect queue wait, request duration, retries, rebalances and recent deployment/configuration changes. Healthy averages can hide a single hot product or market.

The third lane mitigates and verifies. Roll back a bad change when safe, cap sink concurrency, isolate optional enrichment or scale the limiting stage. Retain events for recovery. Gradually drain backlog with enough spare capacity, and verify sampled source/index versions and deletions rather than relying solely on lower offsets.

**Work the arithmetic:** arrivals are 5,000 events/s and completions 3,000/s, so backlog grows 2,000/s. After five minutes the added backlog is 600,000. To remove 600,000 over another five minutes while arrivals remain 5,000/s, the required completion rate is `5,000 + 600,000/300 = 7,000/s`.

Scaling to 6,000/s still helps, but drains at only 1,000/s, taking ten minutes. This assumes representative event cost and sustainable sink capacity. A backlog of expensive enrichment events behaves differently from the same count of small deletes.

**Would more consumers help?** With eight partitions and eight active consumer owners in one group, a ninth consumer does not gain another partition. With eight partitions and four consumers, more owners may help if those workers are saturated and the sink has headroom. If the index is already rejecting writes, more consumers/retries usually add pressure.

A partition-count change can remap entity keys and disrupt assumed old/new ordering. Plan migration and retain sink version safety. A hot key needing serial semantics may not benefit from ordinary partition increases at all.

**Failure policy:** do not discard updates to make lag green. Coalesce only replaceable states under explicit revocation/delete rules. Poison records need an observable repair owner. Bulk retries need caps, jitter and deadlines so the failed stage can recover.

**Check the design:** observed throughput exceeds arrivals during drain; oldest affected event age improves; index refresh visibility follows; no required deletion/restriction was skipped; normal traffic stays within the SLO while recovery work runs.

Index rejection rate rises with shard CPU after a refresh/mapping change. Roll back the offending change if safe, reduce write concurrency/batch pressure, isolate expensive enrichment and preserve durable events. Do not increase sink retries without bounded backoff/admission.

If arrival is 5,000/s and processing is 3,000/s, backlog grows 2,000/s. To drain a 600,000-record backlog in five minutes while arrival stays 5,000/s requires sustained processing of 7,000/s, assuming representative records and enough downstream capacity.

## 5. Trade-offs

Larger batches improve throughput but may increase latency/timeout/replay size. Coalescing replaceable full-state updates can help, but must not erase revocations or nonreplaceable deltas. A DLQ is a managed repair path, not a dumping ground.

## 6. Alternatives

Fix slow sink/query patterns, isolate workloads, repartition carefully, throttle upstream under policy, or add capacity at the actual bottleneck. Rebuild from snapshot only with a proven change boundary and current version/delete reconciliation.

## 7. Interview answer

“I would first locate whether lag is arrival-driven, partition-skewed or sink-bound. Adding consumers is useful only with spare task and downstream capacity. I mitigate overload, retain replayable work, and track source-to-visible age so a green offset metric does not hide stale products.”

**Follow-ups:** Scale partition count? Key remapping migration. One poison record? Observable quarantine, ownership and repair without falsely declaring complete freshness. How know restored? Lag age, sink success, sampled source/index versions and delete checks.
