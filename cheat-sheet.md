# Final-day cheat sheet

> **Update (recorded 21 December 2026):** round 2 is complete. For round 3, use the [round-3 priority checklist](round-03-search-hld/README.md#priority-checklist) and its [final-day sheet](round-03-search-hld/final-day.md). The note below is kept as round-2 history.

**For your upcoming round 2, use the [HLD pack](rounds/round-2-system-design.md).** Focus on the two full designs, diagrams and correctness/latency follow-ups. Coding/JVM and broad STAR reminders below belong to separate tracks unless the format changes.

## Your Lead signal

Frame scope -> define invariant -> choose simplest safe design -> justify alternatives -> explain failure/rollout -> measure outcome. Personal stories: say what **you** owned and credit partners.

## Search

Authority is catalog/permissions; index is derived. `text` is analyzed, `keyword` exact. BM25 and cosine are not comparable raw scales. Optional vector/rerank must fit a shared deadline; required policy cannot be skipped. Facet semantics must be declared. Price/stock may be advisory; checkout revalidates.

## Kafka/indexing

Order is per partition. Durable sink result before offset commit; concurrent processing commits only a completed prefix. External sinks need atomic source-version guards. Delete retains replay protection. Kafka transactions do not cover arbitrary REST/Elasticsearch.

Backfill needs proven snapshot/change boundary, catch-up and reconciliation. Old generation stays current during rollback. Clock timestamps are not a universal source version.

## Kafka Streams

KStream events; KTable keyed state. Key changes/grouping can repartition. Stateful operations need changelog/recovery. Event/stream time differs from wall-clock. Grace/late-data policy and join semantics depend on operator/version.

## JVM/cache/operations

`equals`/`hashCode` agree; mutable hash keys break lookup. ConcurrentHashMap doesn't make multi-step workflows atomic. Bounded pools, client deadlines, provider isolation; future cancellation may not stop network work. Java 17 is not virtual-thread Java.

Cache keys include scope/query/filter/generation; TTL doesn't prove revocation safety. Coalesce and bound fallback. Diagnose p99 via stage traces and saturation; don't blindly add threads/retries/consumers.

## Coding patterns

Multi-source BFS -> earliest propagation; capture level length for zigzag. Stack -> bracket nesting/count decoding. Null-marked DFS -> unambiguous tree codec. Dutch flag -> don't advance after swapping from high. Counter + bounded heap -> deterministic top-k.

Clarify -> baseline -> invariant -> code -> dry-run -> tests -> complexity. Output size matters; decode is not simply O(encoded length).

## External side effects

Accepted is not delivered. Unknown timeout is not known failure. A local lock isn't a distributed transaction. Use provider idempotency/reconciliation, durable intent and fenced state where required.

## Five real stories

Project/decision, disagreement/influence, incident, mentoring, failure/learning. Metric needs baseline, workload, period and attribution. Use blank templates; never invent achievements to make an answer stronger.

## Two interviewer questions

What is the team's most important current challenge: freshness, relevance, tail latency or reliability? Where does the Lead own architecture versus influence partner teams?

**For round 2:** draw product search and ratings/reviews, walk requests/updates, defend invariants and explain failure/recovery/rollout. Search/Kafka/cache deep dives are supporting material; notification/rate-limiter HLDs are backup. Your HLD format is confirmed, but the exact prompt and duration are not. Deprioritize BFS/JVM exercises for this round.
