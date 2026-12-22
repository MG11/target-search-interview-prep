# Final-day sheet: Round 3 search HLD

> Read this once aloud the day before, then put it away. It summarizes the
> eight practice answers; it doesn't predict the prompt
> ([R3-S01](sources.md#user-supplied-and-role-evidence)). All numbers are
> interview assumptions, not Target production facts.

**Opening, about 30 seconds:** "Search results are a derived projection of
data that other systems own. Before I draw anything, I'd like to agree on the
query mix, scale, freshness and who owns price, stock and eligibility. Then
I'll name the one result we must never show, run the numbers, define the API
and data model, and spend the second half on failure, recovery and rollout."

## Boundaries: say the rule, not a slogan

| Topic | Rule |
|---|---|
| Authority | Catalog, price, inventory and policy have different owners. The index is rebuildable |
| Eligibility | Applied inside every retrieval branch. A policy failure never degrades to "allow" |
| Identifiers | Resolved exactly, never through ANN alone. A missing shard returns `503`, never "not found" |
| Filters | A hard filter is never relaxed to fill a page. Expand within a bound, then fall back to exact scoring or underfill honestly |
| Versions | Compared within one authority only. Conditional writes, so arrival order doesn't matter |
| Deletes | Versioned tombstones that outlive the replay window and dominate older writes |
| Kafka | Durable sink write before the contiguous offset commit. Exactly-once covers Kafka, not the index |
| Vectors | A query is encoded by the same model as the generation it searches. Never mix spaces |
| Cutover | One manifest binds index generation, query encoder and ranker. The rollback target stays current |
| Features | Training uses values with event time **and** availability time at or before the impression |
| Serving | One deadline, a bulkhead per dependency, cancellation at the transport, `mode` and `coverage` in every response |
| Cache | Complete keys; partial results never cached as complete; personalized responses never in shared caches |
| Suggestions | Nothing below the privacy floor of 50 distinct users in 30 days |
| Launch | SRM invalidates the scorecard. Guardrails can stop a launch that wins on the primary metric |

## Numbers to derive, not recite

| Answer | Numbers |
|---|---|
| [H01](individual-solutions/H01-hybrid-product-search.md) | 10M × 768 × 4 B = 30.72 GB of raw vectors. 10k QPS × 0.7 = 7k QPS past the cache. RRF k = 60. Rerank the top 200 in 30 ms. Revisit a separate vector DB above 50M vectors or 5k vector writes/s |
| [H02](individual-solutions/H02-filtered-vector-retrieval.md) | Selectivity 3%: 100 / 0.03 ≈ 3,334 post-filter candidates. Ladder 100 → 400 → 1,600 → 3,200 under a 4,000 cap, at most 5,300 examined |
| [H03](individual-solutions/H03-near-real-time-indexing.md) | Freshness p99: policy 10 s, inventory 30 s, price 60 s, catalog 5 min. Version = epoch × 2^40 + sequence |
| [H04](individual-solutions/H04-distributed-serving.md) | 112k shard RPCs/s. Tail exposure 1 − 0.99^8 ≈ 7.7%, or 14.9% for 16 calls. Per-shard k′ = 72 for a global top 300. Cache loss adds 43% load. Hedges ≤ 5% extra |
| [H05](individual-solutions/H05-zero-downtime-migration.md) | Gates: NDCG@10 within 0.5%, recall@100 ≥ 0.95, identifiers 100% at rank 1. Shadow 5% for 2 days. Canary 1 → 10 → 50%. Rollback window 7 days. About 13 days of double capacity |
| [H06](individual-solutions/H06-ranking-feature-store.md) | Per pod: 2.0 GB static (10M × 50 × 4 B) + 0.48 GB fast + 0.24 GB row map = 2.72 GB, 4.72 GB while swapping snapshots. 1.4M candidate rows/s rule out per-item remote reads. Feature fetch p99 ≤ 8 ms |
| [H07](individual-solutions/H07-autocomplete-trending.md) | 50k keystroke requests/s; 8 suggestions in 50 ms; edge cache 5 min. Count-Min w = ⌈e/ε⌉, d = ⌈ln(1/δ)⌉ |
| [H08](individual-solutions/H08-relevance-evaluation.md) | NDCG@3: R7 0.6885, R8 0.8839. About 3.04M visitors per arm, 14 days. Guardrails: p99 latency, errors and timeouts, zero-result rate, revenue per visitor |

## Races to tell in one minute each

- **Inventory before product (H03).** Stock for V123 is applied to state but
  held invisible (orphans expire after 7 days). The catalog create later makes
  V123 visible with the current stock.
- **Crash before commit (H03).** The writer indexes offset 1,000 (V123, seq 2)
  and crashes before committing 1,001. The new writer resumes at 1,000 and
  rewrites the same version under `external_gte`, which is idempotent. A
  zombie's older seq 1 gets `409`.
- **Delete during backfill (H05).** A live delete at version 6 reaches G2
  before the snapshot's version 5 bulk write. That write gets `409`, which
  counts as success, so the item stays deleted.
- **Alias before encoder (H05).** E1 query vectors would hit E2 documents. Ship
  one manifest instead.
- **Late backfill (H06).** A row with event time 10:30 that became available
  the next day passes an event-time join for a 10:45 impression, but serving
  never saw it. Require `event_ts` and `available_ts` at or before the
  impression, or train on logged served values.

## JVM reminders

- `CompletableFuture.cancel(true)` doesn't interrupt anything: the future
  completes while the socket and CPU work continue. Use gRPC deadlines and
  call cancellation, and check `Context.isCancelled()` in scoring loops.
- Never block an event loop. Blocking clients run on bounded executors, one
  per dependency, with separate connection pools; these are the bulkheads.
- Virtual threads make blocking cheap but add no cancellation, so deadlines
  and bulkheads are still required.
- Kafka Streams exactly-once (`exactly_once_v2`) covers state stores and output
  topics. An external sink needs idempotent conditional writes.

## P0 in one breath

Roles: incident commander, operations, communications, scribe and subject
experts.
- T+0: acknowledge and declare.
- T+5: assign roles and ask what changed.
- T+10: **mitigate before diagnosing**: roll back, use kill switches, shed
  load.
- T+15: first stakeholder update.
- T+30: verify recovery on the SLOs.
- Within 48 h: blameless postmortem with owned actions.

## Evidence in one line

No exact Target Lead Search round-3 prompt has been verified. Adjacent round-3
reports are Senior or L5, publication-dated only, and include project-heavy
rounds. Practice timing isn't historical timing.

**Close:** "The core trade-off is freshness and recall against a fixed latency
budget. I keep eligibility and identifiers strict, let derived data be briefly
stale with honest labels, bound every fan-out and retry, and make cutover and
rollback a single, rehearsed step. I'd ship the simplest version on the
existing engine and evolve from measured bottlenecks."
