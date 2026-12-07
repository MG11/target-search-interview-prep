# Final-day cheat sheet

**Historical round-one sheet.** For Search-Team Round 2 use the
[current final-day sheet](round-02-system-design/final-day.md); coding priorities
below are not a prediction of the system-design round.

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

**Do not memorize every file.** Projects, search/Kafka correctness, JVM honesty, one HLD and BFS are the core; the rest is backup. Actual round/team format remains unconfirmed.
