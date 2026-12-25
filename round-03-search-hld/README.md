# Round 3: search-focused HLD — start here

> **Status, as recorded on 21 December 2026.** Round 2 is complete; its pack stays
> unchanged as [historical round-2 material](../rounds/round-2-system-design.md).
> Round 3 is scheduled. Recruiter guidance, as relayed by you ([R3-S01](sources.md#user-supplied-and-role-evidence)):
> it will be **"mostly high level design around search"**. No exact Target Lead
> Search round-3 prompt has been verified. The format, interviewer, location,
> duration, time and date are unknown. All eight answers below are **practice
> only**; they are preparation priorities, not predictions of what will be asked.

## Priority checklist

This is the **study order**, ranked by expected value for a search-HLD round for
this role. It is deliberately separate from evidence chronology, which is kept in
the [answer index](individual-solutions/README.md#evidence-chronology) and the
[source ledger](sources.md). Tick a box only when every "Ready when" item is true
without notes. Each item's prerequisites link to that answer's full list and a
three-question self-check; do the self-check before the 60-minute pass.

- [ ] **1. [Hybrid product search](individual-solutions/H01-hybrid-product-search.md)**:
  exact SKU and natural-language queries through analyzers, BM25, ANN,
  eligibility, fusion/dedup/reranking, facets, sorting and pagination. Covers
  "why not vectors alone?" and "when to add a vector DB vs. the existing stack?".
  - Prerequisites ([full list and self-check](individual-solutions/H01-hybrid-product-search.md#prerequisites)):
    start here; no earlier answer needed. Concepts: [postings and analyzers](concepts.md#c1-postings-lists-and-analyzers), [BM25](concepts.md#c2-bm25-scoring), [embeddings and ANN](concepts.md#c3-embeddings-similarity-and-ann-indexes), [RRF](concepts.md#c4-reciprocal-rank-fusion), [facets, bitmaps and sketches](concepts.md#c5-facets-and-bitmaps).
    Refreshers: [T01 search basics](../questions/T01-search-fundamentals.md), [T02 hybrid search](../questions/T02-hybrid-search.md).
  - Ready when: you can draw the query path from memory in five minutes; route
    `TCIN 12345678`, `iphone 15 case` and `comfy couch for small apartment`
    differently and justify it; give the facet and price-sort semantics in one
    sentence each; and state the 30.72 GB vector math.
- [ ] **2. [Filtered vector retrieval](individual-solutions/H02-filtered-vector-retrieval.md)**:
  running shoes under INR 5000, size 8, available near me, when only 3 of the
  ANN top 100 qualify.
  - Prerequisites ([full list and self-check](individual-solutions/H02-filtered-vector-retrieval.md#prerequisites)):
    builds on [H01](individual-solutions/H01-hybrid-product-search.md). Concepts: [embeddings and ANN](concepts.md#c3-embeddings-similarity-and-ann-indexes), [facets, bitmaps and sketches](concepts.md#c5-facets-and-bitmaps), [ranking metrics](concepts.md#c10-ranking-and-retrieval-metrics).
    Refreshers: [T02 hybrid search](../questions/T02-hybrid-search.md).
  - Ready when: you can compute selectivity and the 3,334-candidate post-filter
    requirement; choose among filter-aware ANN, bounded expansion, exact filtered
    scoring and honest underfill; and design an HNSW vs. ScaNN benchmark at equal
    filtered recall without claiming a universal winner.
- [ ] **3. [Near-real-time indexing](individual-solutions/H03-near-real-time-indexing.md)**:
  independent catalog, price and inventory streams; inventory arriving before an
  older product; per-authority versions; Kafka Streams; late and duplicate events;
  tombstones; crash after the sink write but before the offset commit; gaps,
  epochs and reconciliation.
  - Prerequisites ([full list and self-check](individual-solutions/H03-near-real-time-indexing.md#prerequisites)):
    builds on [H01](individual-solutions/H01-hybrid-product-search.md). Concepts: [Kafka](concepts.md#c7-kafka-ordering-offsets-and-transactions), [refresh and merge](concepts.md#c6-refresh-flush-and-segment-merges).
    Refreshers: [T03 crash before commit](../questions/T03-kafka-correctness.md), [T04 Kafka Streams](../questions/T04-kafka-streams.md), [T05 consumer lag](../questions/T05-consumer-lag.md), [D01 stale updates](../questions/D01-ingestion-review.md).
  - Ready when: you can replay the crash sequence and prove no stale overwrite;
    explain why Kafka exactly-once does not cover the search sink; and say where
    the tombstone lives and for how long.
- [ ] **4. [Distributed serving](individual-solutions/H04-distributed-serving.md)**:
  multiple systems and shards, one deadline, fan-out top-K and merge limits, JVM
  cancellation and bulkheads, cache loss, a slow channel, partial vs. mandatory
  failures, and a P0 drill.
  - Prerequisites ([full list and self-check](individual-solutions/H04-distributed-serving.md#prerequisites)):
    builds on [H01](individual-solutions/H01-hybrid-product-search.md). Concepts: [JVM concurrency](concepts.md#c8-jvm-concurrency-and-cancellation), [resilience](concepts.md#c9-resilience-patterns).
    Refreshers: [T08 tail latency](../questions/T08-tail-latency.md), [J02 executors](../questions/J02-jvm-concurrency.md), [T06 Redis caching](../questions/T06-redis.md); for the P0 drill, your own [B03 incident](../questions/B03-incident.md).
  - Ready when: you can split a 200 ms budget; compute the 1 - 0.99^8 tail
    exposure; classify each dependency as mandatory or optional; explain why
    `CompletableFuture.cancel(true)` does not stop remote work; and run the
    first 15 minutes of a P0.
- [ ] **5. [Zero-downtime index and embedding-model migration](individual-solutions/H05-zero-downtime-migration.md)**:
  snapshot/CDC, dual apply, deletes, no mixed vector spaces, shadow evaluation,
  atomic cutover, a current rollback target, corruption and region loss.
  - Prerequisites ([full list and self-check](individual-solutions/H05-zero-downtime-migration.md#prerequisites)):
    builds on [H01](individual-solutions/H01-hybrid-product-search.md) and [H03](individual-solutions/H03-near-real-time-indexing.md). Concepts: [embeddings and ANN](concepts.md#c3-embeddings-similarity-and-ann-indexes), [refresh and merge](concepts.md#c6-refresh-flush-and-segment-merges), [ranking metrics](concepts.md#c10-ranking-and-retrieval-metrics).
    Refreshers: [T07 search migration](../questions/T07-search-migration.md), [T02 hybrid search](../questions/T02-hybrid-search.md).
  - Ready when: you can name the snapshot/CDC boundary; show why a delete during
    backfill cannot resurrect a product; state the cutover unit (index generation
    plus query encoder plus ranker); and give the go/no-go gates and rollback trigger.
- [ ] **6. [Low-latency ranking feature store](individual-solutions/H06-ranking-feature-store.md)**:
  online/offline skew, point-in-time training, batch reads, stale or missing
  features, hot keys, versioning and fallback.
  - Prerequisites ([full list and self-check](individual-solutions/H06-ranking-feature-store.md#prerequisites)):
    builds on [H01](individual-solutions/H01-hybrid-product-search.md) and [H04](individual-solutions/H04-distributed-serving.md). Concepts: [Kafka](concepts.md#c7-kafka-ordering-offsets-and-transactions), [resilience](concepts.md#c9-resilience-patterns), [ranking metrics](concepts.md#c10-ranking-and-retrieval-metrics).
    Refreshers: [T06 Redis caching](../questions/T06-redis.md), [T04 Kafka Streams](../questions/T04-kafka-streams.md), [Feast point-in-time joins](https://docs.feast.dev/getting-started/concepts/point-in-time-joins).
  - Ready when: you can explain event time vs. availability time with a leak
    example; size the 2 GB replicated item-feature table; and describe the
    fallback ladder from the full model to fusion order.
- [ ] **7. [Autocomplete and trending queries](individual-solutions/H07-autocomplete-trending.md)**:
  prefixes, heavy hitters, event-time windows, skew, abuse/privacy and
  personalization.
  - Prerequisites ([full list and self-check](individual-solutions/H07-autocomplete-trending.md#prerequisites)):
    builds on [H03](individual-solutions/H03-near-real-time-indexing.md). Concepts: [postings and analyzers](concepts.md#c1-postings-lists-and-analyzers), [facets, bitmaps and sketches](concepts.md#c5-facets-and-bitmaps), [Kafka](concepts.md#c7-kafka-ordering-offsets-and-transactions), [resilience](concepts.md#c9-resilience-patterns).
    Refreshers: [C09 top-k queries](../questions/C09-top-k.md), [T04 Kafka Streams](../questions/T04-kafka-streams.md), [T05 consumer lag](../questions/T05-consumer-lag.md).
  - Ready when: you can size the prefix table; compute the Count-Min width from
    e/ε; explain watermarks and late events; and say which suggestions may never
    appear (privacy floor) and why.
- [ ] **8. [Relevance evaluation and experiments](individual-solutions/H08-relevance-evaluation.md)**:
  judgments, ANN recall vs. NDCG/MRR, click bias, assignment and exposures, A/B
  guardrails, quality vs. latency/availability, rollout and rollback.
  - Prerequisites ([full list and self-check](individual-solutions/H08-relevance-evaluation.md#prerequisites)):
    builds on [H01](individual-solutions/H01-hybrid-product-search.md), [H02](individual-solutions/H02-filtered-vector-retrieval.md) and [H04](individual-solutions/H04-distributed-serving.md). Concepts: [ranking metrics](concepts.md#c10-ranking-and-retrieval-metrics), [RRF](concepts.md#c4-reciprocal-rank-fusion), [embeddings and ANN](concepts.md#c3-embeddings-similarity-and-ann-indexes).
    Refreshers: [T02 hybrid search](../questions/T02-hybrid-search.md), [product search HLD](../01-product-search.md).
  - Ready when: you can compute NDCG@3 by hand; explain why 99% ANN recall can
    coexist with poor NDCG; derive the roughly 3.04M users-per-arm sample size;
    and name three guardrails that would stop a launch.

## Fundamentals to refresh

Short seven-part concept answers live in [concepts.md](concepts.md). Use them
when an interviewer drills into a mechanism mid-design.

- [ ] [C1. Postings lists and analyzers](concepts.md#c1-postings-lists-and-analyzers)
- [ ] [C2. BM25 scoring](concepts.md#c2-bm25-scoring)
- [ ] [C3. Embeddings, similarity and ANN indexes](concepts.md#c3-embeddings-similarity-and-ann-indexes)
- [ ] [C4. Reciprocal rank fusion](concepts.md#c4-reciprocal-rank-fusion)
- [ ] [C5. Facets and bitmaps](concepts.md#c5-facets-and-bitmaps)
- [ ] [C6. Refresh, flush and segment merges](concepts.md#c6-refresh-flush-and-segment-merges)
- [ ] [C7. Kafka ordering, offsets and transactions](concepts.md#c7-kafka-ordering-offsets-and-transactions)
- [ ] [C8. JVM concurrency and cancellation](concepts.md#c8-jvm-concurrency-and-cancellation)
- [ ] [C9. Resilience patterns](concepts.md#c9-resilience-patterns)
- [ ] [C10. Ranking and retrieval metrics](concepts.md#c10-ranking-and-retrieval-metrics)

## Ready-for-round criteria

You are ready when all of these are true, spoken aloud, without notes:

1. **Open every answer the same way.** Spend two minutes on clarifying questions,
   then name the one correctness boundary that must never fail silently (for
   example, a stale overwrite, a policy-ineligible result, or a mixed vector space).
2. **Run the numbers.** For any of the eight, produce capacity math within five
   minutes: QPS, fan-out, bytes, memory and replica count, with each number
   labelled as an assumption.
3. **Draw two diagrams.** Sketch one left-to-right architecture and one sequence
   per answer, and walk one success path and one failure path through them.
4. **Define degraded semantics.** For each dependency, say whether it is
   mandatory or optional, what the response `mode` reports, and what is never cached.
5. **Defend a trade-off both ways.** Examples: RRF vs. calibrated score blending,
   filter-aware ANN vs. exact filtered scoring, Kafka Streams vs. a plain
   consumer, and an existing engine vs. a separate vector DB.
6. **Lead the operation.** Explain the canary gates, rollback trigger, P0 roles
   and update cadence, plus who owns each dependency.
7. **Use real experience truthfully.** If asked about your own system, start from
   your factual [project prompt](../questions/B01-project.md) or
   [incident prompt](../questions/B03-incident.md). Use these designs as lenses,
   never as invented history.
8. **Finish on time.** Deliver a full mock from [mock-interview.md](mock-interview.md)
   in 60 minutes, with each section within its time box.

## Files in this round

| File | Use it for |
|---|---|
| [framework.md](framework.md) | The 60-minute interactive flow, checkpoints and search-specific correctness checklists |
| [individual-solutions/](individual-solutions/README.md) | Eight standalone 15-section HLDs in priority order, plus a separate evidence chronology |
| [concepts.md](concepts.md) | Ten fundamentals in the seven-part concept format |
| [mock-interview.md](mock-interview.md) | A focused, timed mock with interviewer branches, rubric and red flags |
| [study-plan.md](study-plan.md) | Flexible plans for 3 hours, 1 day or 3 days, plus the final 24 hours |
| [final-day.md](final-day.md) | One-page review: boundaries, numbers, races and JVM reminders |
| [coverage.md](coverage.md) | Requirement-to-answer coverage, source dispositions and deferred prompts |
| [sources.md](sources.md) | Round-3 evidence ledger with separate date types and provenance labels |
| [review.md](review.md) | Three review passes and the validation commands |
| [diagrams/](diagrams/text-diagrams.md) | 16 left-to-right PNGs with editable SVGs and text companions; no Mermaid |

Existing repository material, still valid and **not** duplicated here:
[product search HLD](../01-product-search.md),
[ratings and reviews HLD](../02-ratings-reviews.md),
[system-design guide](../system-design-guide.md),
[hybrid search](../questions/T02-hybrid-search.md),
[Kafka correctness](../questions/T03-kafka-correctness.md),
[Kafka Streams](../questions/T04-kafka-streams.md),
[search migration](../questions/T07-search-migration.md),
[tail latency](../questions/T08-tail-latency.md),
[JVM concurrency](../questions/J02-jvm-concurrency.md) and the
[leadership track](../rounds/leadership.md).

## How to use the answers in the room

Each answer is a reference for a **conversation**, not a script. Follow its
timing table, ask before going deep, and let the interviewer choose branches.
All traffic, catalog, latency and cost numbers are explicit interview
assumptions, not Target production facts. Technologies are reasoned choices with
alternatives; public engineering context such as the
[Google Cloud and Target blog](sources.md#official-and-public-engineering-context)
is not a statement about current internal architecture.

The runnable search primitives (RRF fusion, bounded filtered expansion,
per-authority version gating, as-of feature lookup, Count-Min and Space-Saving
sketches, and NDCG/MRR/recall) are in
[practice/search_hld.py](../practice/search_hld.py). Run them with
`python3 -m practice.demo search-hld` from the repository root. To validate
everything, run `python3 validate_playbook.py`.

Target's official guidance expects independent answers during interviews
([root S03](../sources.md#direct-support-for-these-two-designs)). Use this
material beforehand, never during the interview.
