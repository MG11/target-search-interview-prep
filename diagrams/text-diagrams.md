# Left-to-right text companions

The PNG/SVG diagrams show three detailed lanes for every design topic. These compact Unicode companions preserve the main flow for quick revision; they do not replace the diagrams or their failure/transaction explanations.

## Product search

`Catalog + outbox → Kafka → normalizer → guarded writer → lexical/vector indexes`

`Client → policy + cache → parallel retrieval → fusion/rerank → response`

`Snapshot + CDC → build generation → reconcile/canary → activate/current rollback`

## Ratings and reviews

`Author → idempotent API → purchase eligibility → revision/state/outbox transaction`

`Outbox → queue → exact-revision moderation → conditional publication → public reads`

`Full contribution event → version check → atomic old/new delta → summary`

## T01: search fundamentals

`Documents → analyzer/mapping → postings per shard → refresh/replicas`

`Query → relevant shard copies → local top-K → merge/facets → response`

`PIT + query fingerprint → last sort keys → bounded next page → explicit expiry`

## T02: hybrid search

`Policy/model generation → parallel lexical + ANN → dedupe/rank fusion → bounded rerank`

`Source/model version → embedding worker → conditional attach → compatible index`

`New generation → quality/recall/load checks → canary → activate/rollback`

## T03: Kafka correctness

`Source transaction/outbox → relay → entity-keyed Kafka → consumer`

`Read record → atomic versioned sink write → durable acknowledgment → contiguous offset commit`

`Crash after write → replay → duplicate/stale no-op → verify tombstone/retention`

## T04: Kafka Streams

`Events → timestamp/validation → choose key/repartition → assigned task`

`Event-time window → keyed local state → changelog/output → guarded external projection`

`Task failure → valid ownership → restore changelog → resume with declared late-data policy`

## T05: consumer lag

`Source arrivals → partition backlog → consumer/enrichment → index/refresh visibility`

`User impact → per-stage bottleneck → targeted mitigation → correctness guardrails`

`Arrival + backlog/drain-time → required throughput → controlled drain → visible-version checks`

## T06: Redis

`Trusted scope/key → cache lookup → coalesced bounded origin → eligible cached result`

`Authority change → projection/invalidation → stale-refill guard → required visibility boundary`

`Redis loss → bounded fallback → safe stale or explicit failure → gradual recovery`

## T07: search migration

`Snapshot + CDC boundary → backfill/live events → guarded writer → candidate generation`

`Reconciliation → shadow/load → canary → atomic activation`

`Maintain old path → detect regression → route back to current target → retire deliberately`

## T08: tail latency

`One deadline/auth → parallel bounded retrieval → fusion/ranking budget → truthful response`

`User p99/SLO → stage traces → saturation/skew → cause hypothesis`

`Safe rollback → admission/bulkheads → permitted degradation → quality/freshness checks`

## T09: CAP

`Authoritative request → fenced valid owner → partition-safe decision → durable outcome`

`Safe public read → regional projection → required current policy → permitted response`

`Topology restored → fence old owner → replay/reconcile → reopen`

## Notifications

`Producer → authenticated API → intent/delivery/outbox transaction → channel queue`

`Conditional claim → current policy/template → bounded provider call → durable outcome`

`Unknown outcome → provider lookup/dedupe contract → authenticated callbacks → repair/status`

## Rate limiter

`Trusted identity/cost → rule adapter → shared bucket authority → forward or deny`

`Load state/time → capped refill → atomic check/debit → persist/result`

`Rule migration → fenced/failover contract → bounded regional budget → outage policy`

Provider dispatch and distributed quota enforcement are production designs, not functionality implemented by the local Python examples.
