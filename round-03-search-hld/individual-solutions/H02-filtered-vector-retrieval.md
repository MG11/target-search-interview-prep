# H02. Filtered vector retrieval: when 3 of the top 100 qualify

> **Provenance:** ENGINEERING SYNTHESIS. **Practice only**: this is not a
> reported Target interview question. The scenario (running shoes under
> INR 5,000, size 8, available near me, with 3 of the ANN top 100 qualifying)
> is an illustrative practice prompt. It was chosen from your relayed recruiter
> guidance ([R3-S01](../sources.md#user-supplied-and-role-evidence)) and the
> role's hybrid-IR requirement ([R3-S02](../sources.md#user-supplied-and-role-evidence)).
>
> - **Engine behavior:** cross-checked against official Elastic documentation
>   ([R3-S14 and R3-S15](../sources.md#official-and-public-engineering-context),
>   retrieved 21 Dec 2026). That documentation describes one engine, so it is
>   not an all-engine guarantee.
> - **Topic context:** R3-S10, R3-S12 and R3-S13 frame the topic only. No
>   third-party benchmark numbers are adopted.
> - **Dates:** no date asked (original practice).
> - **Assumptions:** the store network, prices, catalog shares and thresholds
>   are interview assumptions.

**Practice prompt:** a shopper searches "running shoes" with price ≤ INR 5,000,
shoe size 8 and "available near me". The vector index returns its top 100
neighbours, but only 3 satisfy the filters. Design retrieval that returns a
full, relevant and eligible page within the latency budget, or says honestly
why it cannot.

## Prerequisites

Have these ready before the 60-minute route. They are background, not
dependencies: the answer below stands alone. Do the self-check first and open a
link only for a question you can't answer in about a minute.

| Prerequisite | Type | Why this answer needs it |
|---|---|---|
| [H01 Hybrid product search](H01-hybrid-product-search.md) | Earlier answer | The retrieval branches and eligibility rules this answer makes filter-aware |
| [C3 Embeddings, similarity and ANN indexes](../concepts.md#c3-embeddings-similarity-and-ann-indexes) | Concept | HNSW and ScaNN search parameters, and why recall is a floor |
| [C5 Facets and bitmaps](../concepts.md#c5-facets-and-bitmaps) | Concept | Bitmap ANDs count the eligible set that picks the retrieval strategy |
| [C10 Ranking and retrieval metrics](../concepts.md#c10-ranking-and-retrieval-metrics) | Concept | Recall against exact search, the yardstick for a fair benchmark |
| [T02 Lexical plus vector search](../../questions/T02-hybrid-search.md) | Refresher | ANN recall against an exact baseline |
| [Elastic: filtered kNN search](https://www.elastic.co/docs/solutions/search/vector/knn/filtered-knn-search) and [kNN overview](https://www.elastic.co/docs/solutions/search/vector/knn) | Official docs | One engine's documented pre- versus post-filtering; not a guarantee for other engines |

**Hands-on:** from the repo root, run `python3 -m practice.demo search-hld`. The
three `filtered` lines show the bounded expansion ladder, the exact fallback and
an honest underfill ([what each line shows](../../practice/README.md)).

**Self-check**

1. Why does the size of the eligible set decide between filter-aware ANN,
   post-filtering and exact scoring?
   ([C5](../concepts.md#c5-facets-and-bitmaps),
   [C3](../concepts.md#c3-embeddings-similarity-and-ann-indexes))
2. In Elastic's documented example, which filter is pre-filtering and which is
   post-filtering? ([C3](../concepts.md#c3-embeddings-similarity-and-ann-indexes))
3. Why compare HNSW and ScaNN at the same filtered recall rather than with
   matching parameters? ([C3](../concepts.md#c3-embeddings-similarity-and-ann-indexes),
   [C10](../concepts.md#c10-ranking-and-retrieval-metrics))

## 60-minute interview route

| Minutes | Sections | Conversation |
|---|---|---|
| 0-5 | 1 | "Near me", size normalization, page size, recall target and the engine in use |
| 5-12 | 2-4 | Requirements, then selectivity and candidate math for this exact query |
| 12-20 | 5-7 | Entities, the planner contract, bitmaps and index structures |
| 20-35 | 8-10 | Planner architecture; the exact, filter-aware and bounded-expansion paths on the sequence |
| 35-48 | 11-13 | Scaling bitmaps, caching, deadlines, stale stock, estimator errors and underfill |
| 48-55 | 14-15 | Consistency, the HNSW vs. ScaNN benchmark design, alternatives |
| 55-60 | Close | Follow-ups and the two-minute summary |

## 1. Clarifying questions

| Question | Assumption if unanswered |
|---|---|
| What does "near me" mean? | The user's location maps to at most 5 stores within 15 km. Eligible means in stock at any of them for pickup |
| Which size system? | Sizes are normalized at ingest into `shoe_size_canonical`; size 8 means that canonical value |
| How many results are needed? | A page of 24, and up to 100 eligible candidates to feed the reranker |
| What recall is acceptable? | Filtered recall@24 ≥ 0.95 against exact filtered kNN, in every selectivity bucket |
| How fresh must stock be? | Inventory p99 ≤ 30 s ([H03](H03-near-real-time-indexing.md)) |
| Which engine? | Unknown, so the design is engine-agnostic. Elastic and Lucene behavior is cited only as a documented example |
| Is "running" a filter or text? | Text. Query understanding may add a category scope only when the classifier's confidence is at least 0.9 |

**Correctness boundary:** "Every returned item satisfies every filter on the
latest indexed state. If too few exist, the page underfills and says so; we
never pad with ineligible items or silently drop a filter."

## 2. Functional requirements

1. Return the top-k semantically relevant items that satisfy arbitrary
   conjunctions of filters, covering price range, size, store availability,
   category and the mandatory eligibility clauses.
2. Choose a retrieval strategy per query and shard from the estimated eligible
   count. The strategies are exact filtered scoring, filter-aware ANN and
   bounded expansion with post-filtering.
3. Verify every final hit against the full predicate before it is returned.
4. Underfill honestly, reporting the strategy, the eligible estimate and
   relaxation suggestions with counts. Suggestions include nearby sizes, a
   wider radius and ship-to-home.
5. Feed results into the hybrid fusion of [H01](H01-hybrid-product-search.md),
   where the lexical branch evaluates the same filters exactly.

## 3. Nonfunctional requirements and SLOs

| Property | Target (assumption) |
|---|---|
| ANN branch latency | p99 ≤ 50 ms per request, inside H01's 60 ms retrieval slice |
| Filtered recall@24 | ≥ 0.95 against exact filtered top 24, reported per selectivity bucket |
| Bounded work | ≤ 4 expansion rounds, each asking for k' ≤ 4,000 (100 + 400 + 1,600 + 3,200 = 5,300 examined at most), or until the deadline |
| Eligibility | 0 ineligible results; verification is mandatory |
| Stock freshness | Bitmap watermark lag ≤ 30 s at p99 |
| Transparency | 100% of responses carry `strategy` and `underfilled` |

## 4. Capacity estimates and selectivity math

**Assumptions:**

- **Catalog:** 10M variants, 1.25M per shard on 8 shards. 500k are footwear,
  and 50k of those are running shoes.
- **Filter selectivities:**
  - Price ≤ 5,000: 60% of footwear
  - Size 8: 10% of footwear
  - In stock at one of 5 nearby stores: 50%
- **Independence:** the shares are assumed independent here. Bitmaps measure
  the real joint count later.

| Quantity | Calculation | Result |
|---|---|---|
| Joint filter selectivity | 0.6 × 0.1 × 0.5 | **3%** |
| Eligible running shoes | 50,000 × 0.03 | **1,500** |
| Eligible footwear without a category scope | 500,000 × 0.03 | 15,000 |
| Global selectivity, category-scoped | 1,500 / 10M | **0.015%** |
| Global selectivity, unscoped | 15,000 / 10M | 0.15% |
| Post-filter candidates for 100 eligible at a local 3% | 100 / 0.03 | **≈ 3,334** |
| Post-filter candidates for a page of 24 | 24 / 0.03 | 800 on average; about 1,100 for a 95% chance (binomial) |
| Post-filter candidates at global 0.015% with no semantic locality | 100 / 0.00015 | ≈ 666,667, infeasible |
| Exact filtered scoring, scoped | 1,500 × 768 multiply-adds | ≈ 1.15M MACs, about 1 ms on one core; 4.6 MB of float32 read |
| Exact filtered scoring, unscoped, per shard | 15,000 / 8 × 768 | ≈ 1.44M MACs per shard, about 1 ms |
| Cluster cost if 20% of retrieval is highly filtered | 7,000 × 0.2 × 11.5M MACs | ≈ 16 GMAC/s, a handful of SIMD cores across 88 shard copies |
| Per-store availability bitmap (100k in-stock variants, sparse containers) | 100,000 × 2 B | ≈ 200 KB |
| All store bitmaps (2,000 stores, assumed) | 2,000 × 200 KB | ≈ 0.4 GB per region, 50 MB per shard copy |

**Why only 3 of 100 qualify:** the unfiltered ANN returns the semantic
neighbourhood of "running shoes", and about 3% of that neighbourhood passes the
filters. Post-filtering therefore keeps 3. Asking for more neighbours helps
only linearly, and fails completely when selectivity is global rather than local.

**How noisy is 3 of 100?** The 95% Clopper–Pearson interval for the rate is
about 0.6% to 8.5%. Use it to choose the next expansion step, not to bet the
whole budget on 3,334.

**Crossover:** at 1.25M docs per shard, an exact-scoring threshold of 20,000
eligible docs per shard corresponds to σ = 20,000 / 1.25M = **1.6%**.

- **Below that selectivity,** exact scoring is cheaper than a graph traversal,
  because filter-aware traversal visits roughly k/σ nodes. For example,
  100 / 0.03 = 3,334 random-access visits, compared with a sequential scan of
  1,500 vectors.
- **Calibrate it:** the 20,000 figure is a starting point. Benchmark it per
  engine and hardware.

## 5. Entities, invariants and data model

| Entity | Fields |
|---|---|
| Variant ordinal | Dense per-shard integer mapped to `variant_id` and `parent_id`; the unit for bitmaps |
| Filterable attributes | `shoe_size_canonical`, `price_minor`, `category`, eligibility flags, versions |
| Store availability bitmap | `store_id` → roaring bitmap of in-stock ordinals, plus `inventory_watermark` (offset and time) |
| Price-bucket bitmaps | `category` × 50 price buckets → bitmap, for fast cardinality on range filters |
| Embedding | int8 vector for traversal, plus float32 for rescoring, with `model_version` |
| Filter plan | `estimated_eligible`, `selectivity`, `strategy`, `params`, `budget` |
| Filtered result | Hits, `strategy`, `examined`, `eligible_found`, `underfilled`, suggestions |

**Invariants:**

- **F1, verify last:** every hit passes the full predicate on the latest indexed
  state, whatever strategy produced it.
- **F2, bounded work:** no strategy exceeds the candidate budget or the
  remaining deadline.
- **F3, explicit underfill:** underfill is never padded and never silently
  relaxed.
- **F4, one vector space:** the query vector and document vectors share
  `model_version`.
- **F5, measured recall:** recall is measured against exact filtered ground
  truth, per selectivity bucket.

## 6. API design and contracts

```text
VectorRetriever.filteredKnn(
    shard, queryVector, modelVersion, filterAst, k,
    budget{maxKPerRound=4000, maxRounds=4, deadline})
  -> FilteredResult{hits[], strategy, examined, eligibleEstimate, eligibleFound, underfilled}

FilterPlanner.plan(shard, filterAst) -> FilterPlan{eligibleEstimate, sigma, strategy, ef, rounds}
Suggestions.relaxations(filterAst, context) -> [{relax, to, addedEligible}]
```

The external response extends H01's shape:

```json
{
  "mode": "full",
  "retrieval": {"vector_strategy": "exact_filtered", "eligible_estimate": 1500,
                "eligible_found": 1500, "underfilled": false},
  "suggestions": []
}
```

An underfilled example, where only 9 items exist:

```json
{
  "retrieval": {"vector_strategy": "exact_filtered", "eligible_estimate": 9,
                "eligible_found": 9, "underfilled": true},
  "suggestions": [
    {"relax": "size", "to": ["7.5", "8.5"], "added_eligible": 31},
    {"relax": "store_radius_km", "to": 30, "added_eligible": 12},
    {"relax": "fulfilment", "to": "ship_to_home", "added_eligible": 64}
  ]
}
```

Suggestion counts come from the same bitmaps, so a suggestion never promises
results that do not exist.

## 7. Storage, schemas and indexes

| Structure | Built from | Used for |
|---|---|---|
| Term postings (`shoe_size_canonical`, `category`, `brand`) | Catalog fields | Exact term predicates |
| Points or BKD trees, plus doc values for `price_minor` | Price stream | Range predicates and sorts |
| Price-bucket bitmaps per category | Price stream | Cardinality estimates for ranges in microseconds |
| Per-store availability bitmaps, per shard | Inventory stream ([H03](H03-near-real-time-indexing.md)) | "Near me" as `OR(store bitmaps)` |
| Eligibility bitmap | Policy stream | Mandatory `AND` |
| HNSW graph (M = 16) over int8 vectors | Embedding pipeline | Filter-aware traversal |
| Float32 vectors on local SSD or page cache | Embedding pipeline | Rescoring the final top ~200 |

**Filter compilation:**

1. Compile the AST into a bitmap expression:
   `eligible ∧ size8 ∧ price_buckets(≤5000) ∧ (s1 ∨ s2 ∨ s3 ∨ s4 ∨ s5)`.
2. Exact-check the boundary price bucket with doc values.
3. Take the cardinality of the resulting roaring bitmap. That is `|E_s|`,
   exact for term and bitmap predicates and refined for the range.

Because the count comes from the real bitmaps, correlated filters such as
"popular sizes sell out" are measured rather than assumed independent.

**Documented engine example.** Elastic's filtered-kNN documentation
([R3-S14](../sources.md#official-and-public-engineering-context)) gives two
placements:

- **Inside the kNN clause:** the filter applies during the approximate search,
  which is pre-filtering.
- **In an enclosing `bool` filter:** the filter applies to the kNN results
  afterwards, which is post-filtering.

The same documentation notes that restrictive filters can require more graph
exploration. The kNN overview
([R3-S15](../sources.md#official-and-public-engineering-context)) states that
Lucene can choose exact scoring over the eligible documents per segment when
that is cheaper.

Other engines, versions and external vector stores behave differently. Verify
the placement and fallback behavior in the engine you run, rather than assuming
it.

## 8. High-level architecture

![Filtered vector retrieval architecture, left to right](../diagrams/h02-filtered-vector-architecture.png)

[Editable SVG](../diagrams/h02-filtered-vector-architecture.svg) ·
[text companion](../diagrams/text-diagrams.md#h02-filtered-vector-architecture)

**Serving lane:** the query, filters and store context pass to the filter
compiler, then to the selectivity estimator (bitmap cardinality per shard),
then to the strategy planner. The planner chooses one per-shard executor:

- exact filtered scoring
- filter-aware ANN
- bounded expansion with post-filtering

The executor's hits go to final predicate verification, then the shard merge,
then H01's fusion with the exactly filtered lexical branch, and finally the
response with strategy and underfill.

**Data lane:** inventory events feed a per-store, per-shard bitmap builder.
Each bitmap snapshot carries an offset watermark. The price, catalog and policy
streams feed index fields and price-bucket bitmaps.

**Operations lane:** a recall sampler runs exact filtered ground truth on 0.1%
of queries, shadowed, and reports by selectivity bucket. A benchmark harness
compares engines at equal recall.

## 9. Component responsibilities

| Component | Responsibility | Failure mode and response |
|---|---|---|
| Filter compiler | AST → bitmap expression, engine filter and lexical filter, all from one source | Unknown field: reject with `400`; never ignore a filter |
| Selectivity estimator | `|E_s|` and σ per shard from bitmap cardinality | Estimate wrong: the planner records estimated vs. actual and adapts thresholds |
| Strategy planner | Picks a strategy per shard from `|E_s|`, σ, the remaining deadline and engine capabilities | A missing capability means exact scoring or expansion |
| Exact filtered scorer | Iterates eligible ordinals, int8 dot products, a top-k heap, then float32 rescoring | `|E_s|` above threshold: never chosen |
| Filter-aware ANN | Traverses the graph through ineligible nodes, collecting only eligible ones; ef scaled by σ within caps | Low σ makes it expensive, so the planner avoids it below the crossover |
| Bounded expansion | Asks for k' = 100, 400, 1,600 and 3,200, re-estimating σ from survivors, until the cap or deadline | Cap reached: exact fallback if `|E_s|` is small, else underfill |
| Verifier | Re-evaluates the full predicate on the final hits against the latest bitmaps and fields | A failing hit is dropped and backfilled from the next candidate |
| Suggestion engine | Relaxation counts from bitmaps | Timeout: omit suggestions |
| Recall sampler | Exact ground truth for sampled queries; recall@24 by bucket | Shadow only; never on the user path |

## 10. Critical request sequence

![Filtered vector retrieval sequence, left to right](../diagrams/h02-filtered-vector-sequence.png)

[Editable SVG](../diagrams/h02-filtered-vector-sequence.svg) ·
[text companion](../diagrams/text-diagrams.md#h02-filtered-vector-sequence)

### Path A: the prompt's query, planned rather than post-filtered

1. **Parse:** query understanding classifies "running shoes" with confidence
   0.94, so it adds the scope `category = running-shoes`. The filters compile
   into one AST.
2. **Estimate:** per-shard bitmap cardinality gives about 188 eligible
   documents per shard, roughly 1,500 total.
3. **Plan:** 188 is far below 20,000, so the planner chooses
   `exact_filtered` on every shard.
4. **Score:** each shard scores its 188 eligible vectors in about 0.2 ms, keeps
   its top 100 and rescores them with float32.
5. **Verify and merge:** the hits pass verification. The merge produces a global
   top 100, all eligible, and the request records 100% filtered recall by
   construction. Fusion with the lexical branch follows.

The original symptom, 3 of 100, never occurs because the system did not ask
an unfiltered index for neighbours.

### Path B: an engine that only post-filters

If vectors sit in a store without filter push-down, use bounded expansion.

| Round | k' asked | Eligible found at about 3% | Decision |
|---|---|---|---|
| 1 | 100 | 3 | σ estimate is about 3% but noisy, so expand geometrically |
| 2 | 400 | about 12 | Still below 24 |
| 3 | 1,600 | about 48 | ≥ 24, so stop if only the page is needed |
| 4 | 3,200 | about 96 | Close to the 100 reranker candidates; the 4,000 cap stops further rounds |

- **Deadline:** each round checks the remaining deadline.
- **Cap reached:** an exact filtered fallback runs if the system can score the
  eligible ordinals locally (int8 copy plus bitmaps). Otherwise the response
  is `underfilled` with suggestions.

### Path C: broad filters

"Running shoes, available near me" alone has σ ≈ 50%. The planner uses
filter-aware ANN with `ef ≈ max(100, k/σ) = 200`, at about the same cost as an
unfiltered search.

| Regime per shard | Example | Strategy |
|---|---|---|
| `|E_s|` ≤ 20,000 (σ ≤ 1.6% at this shard size) | The prompt's query, scoped or unscoped | Exact filtered scoring |
| σ between 1.6% and about 20% | Price and near-me, no size | Filter-aware ANN, ef scaled by σ with a cap of 2,000 |
| σ ≥ about 20% | Near-me only | Filter-aware ANN, or post-filtering with k' = 2–3 × k |
| Engine lacks push-down | External vector store | Bounded expansion, then exact fallback or underfill |

## 11. Scaling, partitioning, hot keys and regions

- **Shard-local bitmaps:** bitmaps use per-shard ordinals, so every shard
  compiles and estimates independently, with no global coordination.
  Store bitmaps take 50 MB per shard copy.
- **Bitmap updates:** inventory events arrive at about 5k/s
  ([H03](H03-near-real-time-indexing.md)), or about 625/s per shard.
  - They are applied to a mutable bitmap, and an immutable copy-on-write
    snapshot is published every second, with a watermark.
  - Queries read one snapshot, so the result is consistent within a request.
- **Hot filter combinations,** such as a sale on popular sizes in a big city:
  cache the compiled bitmap for (store set, size, price bucket, snapshot id)
  for the snapshot's lifetime, about 1 s. Coalesce identical compilations.
- **Category-partitioned sub-indexes** (optional):
  - **Gain:** they raise local selectivity, because "running shoes" becomes
    1,500 of 50k rather than of 10M.
  - **Cost:** more indexes, plus fan-out for cross-category queries.
  - **When:** only if benchmarks show the global graph misses recall in
    mid-σ buckets.
- **Regions:** each region keeps its own bitmaps from its own inventory
  consumer, and readiness requires the watermark to be current.

## 12. Caching, queues, retries, backpressure and DLQs

| Concern | Policy |
|---|---|
| Compiled bitmaps | Keyed by (filter AST hash, store set, snapshot id); expire with the snapshot |
| Cardinality estimates | Same key; reused by the suggestion engine |
| Result windows | H01's key plus the inventory snapshot bucket. TTL is 60 s when availability filters are active |
| Retries | Expansion rounds are the only repeat, and they are deadline-checked. There are no blind retries |
| Backpressure | A per-shard executor pool. When it is saturated, filtered queries rely on the lexical branch, which applies the same filters exactly, and `mode=lexical_only` is set |
| DLQ | None on the read path. Malformed inventory events go to the H03 DLQ, and bitmaps stay on the last good snapshot |

## 13. Bottlenecks and failure scenarios

| Failure | Detection | Behavior |
|---|---|---|
| Inventory lag beyond 2 min | Watermark age | "Near me" is labelled approximate; hydration revalidates the visible page; a "check store" badge appears |
| Estimator wrong because of correlation | Estimated vs. actual eligible ratio | The planner widens its thresholds and the logged error is reviewed |
| Expansion hits the deadline | Round timer | Return what was found with `underfilled=true`; record the strategy |
| Graph degraded after heavy deletes | Recall sampler: low-σ buckets drop below 0.95 | Exact fallback threshold raised temporarily; schedule merge or rebuild |
| Pathological filters (e.g., 40 stores, 30 OR clauses) | AST complexity limits | Cap at the nearest 10 stores; reject more than 50 clauses |
| Bitmap memory pressure | Heap and off-heap metrics | Sparse containers; evict cold compiled bitmaps first |
| Model version mismatch | Version check | ANN skipped, `lexical_only`, alert |

## 14. Replication, consistency, availability and recovery

- **Consistency:** bitmaps are a derived projection of inventory. Each snapshot
  carries a watermark of source offset and event time, and checkout
  revalidates stock authoritatively.
- **Request consistency:** one bitmap snapshot and one index view per request.
  Verification uses the same snapshot, so a request never mixes two inventory
  states.
- **Recovery:** after a node restart, rebuild bitmaps from the latest inventory
  snapshot plus topic replay from its offsets, then pass the readiness gate
  (watermark lag ≤ 30 s) before serving "near me" filters.
- **Availability:** if bitmaps are unavailable, "near me" is a **mandatory**
  filter. The system must not return items as "nearby" without data. It offers
  ship-to-home results instead, labelled as such.

## 15. Trade-offs, alternatives and future evolution

### Filter strategies

| Strategy | Strength | Weakness | Use when |
|---|---|---|---|
| Post-filter the top-k | Simple; works on any ANN | Collapses at low σ: 3 of 100 here | σ is high, or as bounded expansion |
| Filter-aware (pre-filter) ANN | Keeps recall on one graph | Cost grows as σ falls; engine-specific | Mid to high σ, when push-down exists |
| Exact filtered scoring | Perfect recall, predictable cost | Linear in `|E|` | `|E_s|` below the calibrated threshold |
| Partitioned indexes | High local σ | More indexes, cross-partition fan-out | Stable, dominant partitions such as category |
| Predicate-aware graph indexes | Designed for filters | Engine support varies; evaluate before relying on them | When your engine supports them and benchmarks agree |

### A fair HNSW vs. ScaNN benchmark

**Goal:** decide on your own data at equal filtered recall. Neither public
benchmarks ([R3-S12](../sources.md#official-and-public-engineering-context))
nor vendor claims are a substitute.

**Setup:**

1. **Data:** a production catalog snapshot (10M vectors, the real model) and
   50k sampled real queries with their real filter combinations.
2. **Ground truth:** exact filtered top 24 per query, by brute force.
3. **Buckets:** σ below 0.1%, 0.1–1.6%, 1.6–20%, and above 20%.

**Tuning:** sweep each system's knobs to reach filtered recall@24 = 0.95 in
**each** bucket. That is the equal-recall operating point.

- **HNSW:** M, ef_search and quantization.
- **ScaNN-style:** partitions, partitions searched, reordering depth and
  quantization.

**Measurements at that operating point:**

| Measurement | What to check |
|---|---|
| p50 and p99 | Open-loop load at the target QPS |
| QPS per core | Throughput efficiency |
| Memory per vector | Including graph or codebooks |
| Build and retrain time | How long a full rebuild or retrain takes |
| Upsert and delete visibility | Time until a change is searchable |
| Recall after churn | Recall after 10% churn without a rebuild |
| Filter push-down | Whether filters run during or after search |
| Operational burden | Snapshots, restore and observability |

**Decision rule:** pick the option that meets p99 ≤ 50 ms at recall ≥ 0.95 in
every bucket, with acceptable memory and freshness. Report the result per
bucket rather than declaring a universal winner. Behavior depends on
implementation, version and hardware.

**Evolution:** learned cardinality estimation, per-segment adaptive thresholds,
and predicate-aware indexes once supported and proven.

## Cross-cutting concerns

- **Security and privacy:** "near me" uses coarse location (pincode or store
  set), not raw GPS, in logs. Location is used only to select stores and isn't
  stored with queries. Store sets are capped to prevent enumeration scraping
  of stock.
- **Idempotency:** retrieval is read-only. Bitmap updates are version-gated per
  variant, so a duplicate or older inventory event is a no-op
  ([H03](H03-near-real-time-indexing.md)).
- **Observability:**
  - Strategy mix
  - Estimated vs. actual eligible counts
  - Expansion rounds per query
  - Underfill rate by category
  - Recall@24 by σ bucket
  - Watermark lag
  - Verifier drop rate: a rising rate means the bitmaps are stale
- **Testing:**
  - Property test: every returned hit satisfies the predicate.
  - Expansion respects the cap and the deadline.
  - Exact and ANN paths agree on small fixtures.
  - Correlated-filter fixtures for the estimator.
  - Chaos test: stale bitmaps and a node restart before the watermark is
    reached.
  - A benchmark harness in CI on a sample.
- **Deployment and rollback:** planner thresholds are configuration, canaried
  and checked against the recall sampler. Engine or index changes follow
  [H05](H05-zero-downtime-migration.md).
- **Cost:** exact scoring is cheap at low σ (about 16 GMAC/s cluster-wide at 20%
  highly filtered traffic). Bitmaps cost 0.4 GB per region. The real cost risk
  is unbounded expansion, which the cap prevents.

## Interviewer follow-ups

1. **"Why not just ask for k = 10,000?"** It costs latency and memory on every
   query, and still fails when selectivity is global: at 0.015% you would need
   about 666,667 candidates. Planning by measured selectivity is cheaper and
   exact here.
2. **"How do you estimate selectivity cheaply and correctly?"** Use the
   cardinality of the AND and OR of roaring bitmaps. It is exact for term and
   availability predicates, which captures correlation, and price buckets
   refine range predicates. It takes microseconds to a millisecond per shard.
3. **"Where is the crossover between exact and ANN?"** The derived rule: an
   eligible threshold of 20k per shard is σ ≈ 1.6% at 1.25M docs per shard. A
   traversal visiting about k/σ nodes at random costs more than a sequential
   scan of `|E|` vectors there. Calibrate per engine and hardware.
4. **"What does pre-filtering mean in Elastic?"** In the documented example, a
   filter inside the kNN clause applies during the approximate search, while an
   enclosing bool filter applies afterwards. Restrictive filters can cost more
   exploration, and Lucene may choose exact scoring per segment
   ([R3-S14, R3-S15](../sources.md#official-and-public-engineering-context)).
   I'd verify the behavior in our engine and version.
5. **"How do you compare HNSW and ScaNN fairly?"** Tune both to the same
   filtered recall in each selectivity bucket, then compare p99, QPS per core,
   memory, build time and update freshness at that point.
6. **"Only 9 items exist. What does the user see?"** They see the 9 items, plus
   lexical results that satisfy the same filters, plus suggestions with real
   counts. The filter is never silently dropped.
7. **"Stock bitmaps are 3 minutes stale. What happens?"** The watermark alert
   fires, "near me" is labelled approximate, hydration revalidates the visible
   page, and checkout is authoritative.

## Two-minute spoken close

"The 3-of-100 symptom comes from post-filtering an unfiltered ANN. Only about 3%
of the running-shoe neighbourhood is under INR 5,000, in size 8 and in stock
nearby. Getting 100 eligible items that way needs about 3,334 candidates, and
it fails completely when selectivity is global.

So I plan instead of guessing. I compile one filter AST into per-shard roaring
bitmaps and take the exact cardinality. Here that's about 1,500 eligible items,
so I score them exactly: about 1.15M multiply-adds, roughly a millisecond,
with perfect recall.

For broader filters I use filter-aware ANN, with ef scaled by selectivity.
Where an engine only post-filters, I use geometric expansion from 100 up to a
4,000 cap, with an exact fallback or an honest underfill with counted
suggestions. Every hit is re-verified on one bitmap snapshot whose freshness
watermark gates readiness.

The engine behavior I rely on is documented for Elastic and Lucene, not
assumed everywhere. I'd choose between HNSW and ScaNN only by benchmarking at
equal filtered recall per selectivity bucket, then comparing p99, memory and
update freshness."
