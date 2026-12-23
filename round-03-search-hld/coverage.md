# Round 3 coverage and source dispositions

**Scope:** Target Lead Search Engineer, **Round 3**, which your recruiter
described as "mostly high level design around search"
([R3-S01](sources.md#user-supplied-and-role-evidence)). This file traces every
requested topic and subtopic to the section that answers it, and gives every
inspected source a disposition. Nothing is dropped silently.

**Counts:**

| Item | Count |
|---|---|
| Reported Target Lead Search round-3 prompts found | 0 |
| Problem statements you supplied | 0. The eight-topic checklist is a study plan you approved, not interview questions |
| New standalone 15-section HLD answers, all practice only | 8 (H01–H08) |
| Concept answers in [concepts.md](concepts.md) | 10 (C1–C10), in one file, not counted as standalone answers |
| Standalone answers in the repository on this branch | 44: the 36 earlier answers, unchanged, plus H01–H08 |
| Round-3 source-ledger entries | 17 (R3-S01–R3-S17) |
| Adjacent round-3 themes retained below | 7 grouped follow-ups and 3 deferred prompts, from R3-S03–R3-S07 |

**Ordering:** this file follows the study order. Chronology lives in the
[answer index](individual-solutions/README.md#evidence-chronology) and the
[source ledger](sources.md).

## Requirement-to-answer matrix

Section numbers refer to each answer's `## 1.` to `## 15.` headings. "F" means
the "Interviewer follow-ups" section and "Close" means the "Two-minute spoken
close".

### H01. Hybrid product search

| Requested subtopic | Where it's answered |
|---|---|
| Exact identifier (SKU or TCIN) queries | §1, §2, §5 invariants, §6 contract, §7 identifier field, §10 "Three queries" |
| Natural-language queries | §2, §6, §10 "Three queries" |
| Analyzers and multi-fields | §7 schema |
| BM25 | §7, §9 lexical retriever, §10 |
| ANN retrieval and its memory | §4, §7, §9, §10, §13 |
| Eligibility | §5 invariants, §7, §9, §10, §14 |
| Fusion, deduplication and reranking | §9, §10 "Fusion worked example", §15 "Fusion choice" |
| Facets, sorting and pagination | §2, §5 invariant I6, §6 cursor contract, §7 "Defined result set", §9 assembler, §12 |
| Why not vectors alone? | §15 "Why not vectors alone?" and "Why not lexical alone?" |
| When to add a vector DB vs. the existing stack | §15 "When to add a separate vector DB", evolution thresholds, F7 |

### H02. Filtered vector retrieval

| Requested subtopic | Where it's answered |
|---|---|
| The scenario: running shoes under INR 5000, size 8, near me; 3 of the top 100 qualify | §1, §4 "Capacity estimates and selectivity math", §10 Path A |
| Selectivity | §4, §5, §8, §11 |
| Filter-aware ANN vs. pre- and post-filtering | §2, §8, §10 Paths A–C, §15 "Filter strategies" |
| Bounded expansion | §2, §4, §9 planner, §10 Path B |
| Exact filtered fallback and honest underfill | §2, §3, §6 contract, §10, §13 |
| HNSW vs. ScaNN benchmark at equal filtered recall, p99, update cost and memory | §15 "A fair HNSW vs. ScaNN benchmark" |
| No blanket implementation claims | Provenance note; §15. Engine behavior is attributed to R3-S14 and R3-S15 only |

### H03. Near-real-time indexing

| Requested subtopic | Where it's answered |
|---|---|
| Independent catalog, price and inventory streams | §2, §8, §10 sequence A |
| Inventory arriving before an older product | §5 merge rules, §9 held keys, §10 sequence A, F |
| Versions per authority | §5, §6 projection record, §9, §14 |
| Kafka Streams | §7 topics and stores, §8, §15 alternatives |
| Late and duplicate updates | §5, §9, §10, cross-cutting idempotency |
| Tombstones | §5, §7 retention, §10, §13 |
| Replay or crash after the external sink write, before the offset commit | §10 sequence B, plus sequence C for a projector crash |
| Gaps, epochs and reconciliation | §5 epochs, §6 encoded version, §13 gap handling and the lag runbook, §14 rebuilds, F |

### H04. Distributed serving

| Requested subtopic | Where it's answered |
|---|---|
| Multiple systems and shards under one deadline | §3 dependency classes, §4 capacity, §5 `RequestContext`, §10 sequence A |
| Fan-out top-K and merge limits | §4 binomial k' sizing, §9, §11 |
| JVM cancellation and bulkheads | §5, §9 dependency client, §10, §15, F8 |
| Cache loss | §10 sequence C, §12, §13 |
| A slow channel | §9 response writer, §10 sequence D, §13 |
| Partial vs. mandatory failures | §1, §3 dependency classes, §5 honest caching, §6 response `mode` |
| P0 drill | §13 "P0 drill: leading the incident", plus the game-day drill |

### H05. Zero-downtime index and embedding-model migration

| Requested subtopic | Where it's answered |
|---|---|
| Snapshot and CDC boundary | §2, §5, §10 step A |
| Dual apply | §2, §4 dual cost, §5 invariant M3, §8 and §9 live sinks G1 and G2 |
| Deletes during backfill | §2, §3, §10 step A race example |
| No mixed vector spaces | §5 invariants, F, Close |
| Shadow evaluation | §2, §10 step B, §12 (the shadow mirror is shed first) |
| Atomic cutover | §2, §5, §6 manifest, §10 step C |
| A current rollback target | §1, §4 rollback window, §10 step D |
| Corruption | §2, §13 |
| Region loss | §11, §13, §14 |

### H06. Low-latency ranking feature store

| Requested subtopic | Where it's answered |
|---|---|
| Online/offline skew | §2, §5, §8, §11, F |
| Point-in-time training with availability time | §2, §5, §7, §10, §13, F; uses R3-S16 |
| Batch reads | §1, §2, §8, §9 |
| Stale or missing features | §5, §6, §9, §10, §13, §14 |
| Hot keys | §7, §11, §13 |
| Versioning | §5, §6, §7, §12 |
| Fallback | §6, §9, §10, §15 |

### H07. Autocomplete and trending queries

| Requested subtopic | Where it's answered |
|---|---|
| Prefix serving | §4 prefix table, §7, §9, §10 |
| Heavy hitters | §4 Count-Min sizing, §10, §15 |
| Event-time windows | §5, §7, §10, §14 |
| Skew | §11: hot prefixes, stream skew, feedback loops, time and region |
| Abuse | §3, §5, §9, §12 |
| Privacy | §1, §2, §3, §5 privacy floor, §15 |
| Personalization | §1, §6 private endpoint, §9 edge cache rule, §15, F5 |

### H08. Relevance evaluation and experiments

| Requested subtopic | Where it's answered |
|---|---|
| Judgments | §4 judging effort, §9 "Offline evaluation: judgments and gates" |
| ANN recall vs. NDCG and MRR | §9 "ANN recall is not relevance", F |
| Click bias | §9 "Click bias and debiasing" |
| Assignment and exposures | §5, §6, §10 |
| A/B guardrails | §13 statistics, §14 "Guardrails that stop a launch" |
| Quality vs. latency and availability | §13 "Separating quality from latency and availability" |
| Rollout and rollback | §14 "Rollout ladder and rollback" |

### Fundamentals

| Requested fundamental | Concept answer | Applied in |
|---|---|---|
| Postings lists and analyzers | [C1](concepts.md#c1-postings-lists-and-analyzers) | H01 §7, H07 §7 |
| BM25 | [C2](concepts.md#c2-bm25-scoring) | H01 §7, §9 |
| Embeddings and similarity | [C3](concepts.md#c3-embeddings-similarity-and-ann-indexes) | H01 §4, H02, H05 |
| RRF | [C4](concepts.md#c4-reciprocal-rank-fusion) | H01 §10 |
| Facets and bitmaps | [C5](concepts.md#c5-facets-and-bitmaps) | H01 §7, H02 §4, H07 §4 |
| Refresh and merge | [C6](concepts.md#c6-refresh-flush-and-segment-merges) | H03 §4, H05 §10 |
| Kafka | [C7](concepts.md#c7-kafka-ordering-offsets-and-transactions) | H03, H07, H08 |
| JVM concurrency | [C8](concepts.md#c8-jvm-concurrency-and-cancellation) | H04 §9, §10; H06 feature fetch |
| Resilience | [C9](concepts.md#c9-resilience-patterns) | H04, H06 |
| Ranking metrics | [C10](concepts.md#c10-ranking-and-retrieval-metrics) | H08, H02, H05 gates |

### Job-description themes

| Theme from R3-S02 | Where it's practised |
|---|---|
| JVM Java/Kotlin | H04 §9–§10, [C8](concepts.md#c8-jvm-concurrency-and-cancellation), [J02](../questions/J02-jvm-concurrency.md) |
| Kafka Streams | H03, [C7](concepts.md#c7-kafka-ordering-offsets-and-transactions), [T04](../questions/T04-kafka-streams.md) |
| Incremental correctness with minimal downtime | H03, H05 |
| Multi-system serving under tight deadlines and partial degradation | H04 |
| P0 leadership | H04 P0 drill, [B03](../questions/B03-incident.md), [leadership track](../rounds/leadership.md) |
| Hybrid information retrieval | H01, H02, H08 |
| Redis, Elasticsearch, Solr | H01 and H03 (engine), H04 and H06 (Redis), [T06](../questions/T06-redis.md) |

## Source dispositions

Every round-3 source receives exactly one disposition. Study priority doesn't
depend on it.

| Source | What it showed | Disposition |
|---|---|---|
| [R3-S01](sources.md#user-supplied-and-role-evidence) | Recruiter: mostly search HLD | Scope for all eight answers |
| [R3-S02](sources.md#user-supplied-and-role-evidence) | Job description themes | Topic selection; mapped in "Job-description themes" above |
| [R3-S03](sources.md#adjacent-round-3-reports-publication-dates-only) | Senior R3: Google Drive–like HLD | **Deferred, out of scope.** A generic file-storage design, not search; Senior, not Lead Search. If a non-search HLD appears, use the [framework](framework.md) |
| [R3-S04](sources.md#adjacent-round-3-reports-publication-dates-only) | Senior R3: order API design | **Deferred, out of scope.** Transactional order correctness differs from advisory search results and can't be merged with them. The contract habit is practised in every answer's §6 |
| [R3-S05](sources.md#adjacent-round-3-reports-publication-dates-only) | L5 R3: project architecture, Kafka scenarios, hobby projects; the candidate's own project resembled Top-K heavy hitters | **Grouped follow-ups**, listed below. Heavy-hitter *mechanics* inform H07; it was not an assigned question |
| [R3-S06](sources.md#adjacent-round-3-reports-publication-dates-only) | Senior R3: own project plus AdSense-like caching and resilience | **Grouped follow-ups**, listed below. No standalone ad-serving design |
| [R3-S07](sources.md#undated-or-approximately-dated-reports) | SDE2 R3: consumer lag rising with throughput | **Grouped follow-up**, listed below |
| [R3-S08](sources.md#directories-searched-with-no-exact-match) | Hello Interview: six Target entries, including AI/MCP topics | **No match.** Not a Lead Search R3 prompt. The relayed summary didn't list all six titles, so none is invented here |
| [R3-S09](sources.md#directories-searched-with-no-exact-match) | LeetCode company list: two coding tasks | **Out of scope.** Coding, not HLD; existing [coding answers](../questions/README.md) remain available |
| [R3-S10](sources.md#official-and-public-engineering-context) | Filters as set intersections | Context for H01, H02 and C5 |
| [R3-S11](sources.md#official-and-public-engineering-context) | Existing stack vs. a vector database | Context for H01 §15 |
| [R3-S12](sources.md#official-and-public-engineering-context) | ScaNN vs. HNSW in e-commerce | Context for the H02 benchmark design; no numbers adopted |
| [R3-S13](sources.md#official-and-public-engineering-context) | Target and Google Cloud: hybrid search with AlloyDB AI | Public context for H01, H02, H04 and H05; not current architecture |
| [R3-S14](sources.md#official-and-public-engineering-context) | Elastic filtered kNN: pre- vs. post-filtering | Engine-specific note in H02 and C3 |
| [R3-S15](sources.md#official-and-public-engineering-context) | Elastic kNN: exact scoring per segment | Engine-specific note in H02 and C3 |
| [R3-S16](sources.md#official-and-public-engineering-context) | Feast point-in-time joins | H06 training correctness |
| [R3-S17](sources.md#inaccessible-or-unused-references) | Microsoft Research page, timed out | **Unused**; nothing from it appears anywhere |

### Grouped follow-ups: no silently dropped subquestions

| Source | Visible theme | Where it's practised |
|---|---|---|
| R3-S05 | Project architecture | Mock [project-heavy branch](mock-interview.md#branch-h-project-heavy-round), your factual [project prompt](../questions/B01-project.md) |
| R3-S05 | Kafka scenarios | H03 §5, §10 and §13; [C7](concepts.md#c7-kafka-ordering-offsets-and-transactions); [T03](../questions/T03-kafka-correctness.md), [T04](../questions/T04-kafka-streams.md) |
| R3-S05 | Hobby projects | Personal; no answer is written for you. Prepare from real facts with the [project prompt](../questions/B01-project.md) |
| R3-S05 | Top-K heavy hitters (the candidate's own project) | H07 §4 and §10 mechanics; [C5](concepts.md#c5-facets-and-bitmaps); existing coding answer [C09](../questions/C09-top-k.md) |
| R3-S06 | Own project | Same as R3-S05 project architecture |
| R3-S06 | Caching and resilience | H04 §10 sequence C, §12, §13; [C9](concepts.md#c9-resilience-patterns); [T06](../questions/T06-redis.md) |
| R3-S07 | Consumer lag rising with throughput | H03 §13 lag runbook; [C7](concepts.md#c7-kafka-ordering-offsets-and-transactions) lag example; [T05](../questions/T05-consumer-lag.md) |

## Deferred and out of scope

These stay visible as an omission audit. None is an unanswered round-3 search
question.

| Item | Reason |
|---|---|
| Google Drive–like HLD (R3-S03) | Not search; adjacent Senior report |
| Order API design (R3-S04) | Transactional, not search; adjacent Senior report |
| AdSense-like ad-serving design (R3-S06) | Only its caching and resilience follow-ups are in scope |
| AI/MCP-style prompts (R3-S08) | Not search HLD; no exact prompt; titles not relayed |
| Two coding tasks (R3-S09) | Coding, not HLD |
| Generic HLD prompts outside the eight topics | Deferred by assignment; the [framework](framework.md) still applies |

## Access, uncertainty and limits

- No exact Target Lead Search round-3 prompt was verified. Format, duration,
  interviewer, location, date and time are unknown.
- Adjacent reports are anonymous, Senior/L5/SDE2 rather than Lead Search, and
  have publication dates only. They support follow-up practice, not prediction.
- This branch received factual summaries of the pages the coordinating session
  read in Copilot Browser. It didn't re-read them, and no gated content was
  used.
- All traffic, catalog, latency, price, store and cost numbers are interview
  assumptions, not Target production facts.
- Engine-specific behavior is attributed to the named documentation and may
  change between versions.
- No claim of complete internet coverage is made.
